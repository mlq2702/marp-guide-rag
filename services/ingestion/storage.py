
import sqlite3
from pathlib import Path
import hashlib
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit

DATA_DIR = Path(__file__).resolve().parent / "data"
DB_PATH = DATA_DIR / "ingestion.db"


def normalize_url(url):
    parts = urlsplit(url)

    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, parts.query, "")
    )


def make_document_id(url):
    normalized_url = normalize_url(url)

    digest = hashlib.sha256(
        normalized_url.encode("utf-8")
    ).hexdigest()

    return "marp-" + digest[:16]


def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            )
        """)

        # stores the events before they get sent
        connection.execute("""
            CREATE TABLE IF NOT EXISTS outbox_events (
                event_id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                published_at TEXT,
                FOREIGN KEY (document_id)
                    REFERENCES documents(document_id)
            )
        """)


def save_document(title, url):
    init_db()

    normalized_url = normalize_url(url)
    document_id = make_document_id(normalized_url)
    now = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT INTO documents (
                document_id, title, url, status,
                first_seen_at, last_seen_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(document_id) DO UPDATE SET
                title = excluded.title,
                last_seen_at = excluded.last_seen_at
            """,
            (
                document_id,
                title,
                normalized_url,
                "discovered",
                now,
                now
            )
        )


def list_documents():
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            "SELECT document_id, title, url, status FROM documents ORDER BY title"
        ).fetchall()

        return [dict(row) for row in rows]


def save_document_with_event(title, url):
    from publisher import build_document_discovered_event
    import json

    init_db()

    normalized_url = normalize_url(url)
    document_id = make_document_id(normalized_url)
    now = datetime.now(timezone.utc).isoformat()

    # make an event for the pdf
    event = build_document_discovered_event(
        document_id, title, normalized_url
    )

    with sqlite3.connect(DB_PATH) as connection:
        # save both together
        connection.execute("BEGIN IMMEDIATE")

        # see if this pdf is already saved
        existing = connection.execute(
            "SELECT document_id FROM documents WHERE document_id = ?",
            (document_id,)
        ).fetchone()

        if existing:
            # already there, just update the details
            connection.execute(
                """
                UPDATE documents
                SET title = ?, last_seen_at = ?
                WHERE document_id = ?
                """,
                (title, now, document_id)
            )

            return {
                "document_id": document_id,
                "is_new": False
            }

        # add the new document
        connection.execute(
            """
            INSERT INTO documents
            (document_id, title, url, status, first_seen_at, last_seen_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (document_id, title, normalized_url, "discovered", now, now)
        )

        # event goes into the outbox for now
        connection.execute(
            """
            INSERT INTO outbox_events
            (event_id, document_id, event_type, payload, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                event["eventId"],
                document_id,
                "DocumentDiscovered",
                json.dumps(event),
                "pending",
                now
            )
        )

    return {
        "document_id": document_id,
        "is_new": True
    }


def get_pending_events():
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        # get events that still need sending
        rows = connection.execute(
            """
            SELECT event_id, document_id, event_type, payload
            FROM outbox_events
            WHERE status = 'pending'
            ORDER BY created_at, event_id
            """
        ).fetchall()

        return [dict(row) for row in rows]


def mark_event_published(event_id):
    init_db()

    now = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        # rabbitmq accepted it, update the status
        cursor = connection.execute(
            """
            UPDATE outbox_events
            SET status = 'published',
                published_at = ?
            WHERE event_id = ?
              AND status = 'pending'
            """,
            (now, event_id)
        )

        return cursor.rowcount == 1


def prepare_existing_document_events():
    import json
    from urllib.parse import urlparse
    from publisher import build_document_discovered_event

    init_db()
    created = 0

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("BEGIN IMMEDIATE")

        # find the old documents that dont have events
        documents = connection.execute("""
            SELECT d.document_id, d.title, d.url
            FROM documents d
            WHERE NOT EXISTS (
                SELECT 1
                FROM outbox_events e
                WHERE e.document_id = d.document_id
                  AND e.event_type = 'DocumentDiscovered'
            )
        """).fetchall()

        for document_id, title, url in documents:
            hostname = (urlparse(url).hostname or "").lower()

            # only use lancaster links
            if hostname not in ("lancaster.ac.uk", "www.lancaster.ac.uk"):
                continue

            # create the missing event
            event = build_document_discovered_event(
                document_id, title, url
            )

            now = datetime.now(timezone.utc).isoformat()

            # keep it pending until we send it
            connection.execute("""
                INSERT INTO outbox_events
                (event_id, document_id, event_type, payload, status, created_at)
                VALUES (?, ?, ?, ?, 'pending', ?)
            """, (
                event["eventId"],
                document_id,
                "DocumentDiscovered",
                json.dumps(event),
                now
            ))

            created += 1

    return created
