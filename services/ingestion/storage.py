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

    normalized_url = normalize_url(url)
    document_id = make_document_id(normalized_url)
    now = datetime.now(timezone.utc).isoformat()

    event = build_document_discovered_event(
        document_id, title, normalized_url
    )

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute(
            "SELECT document_id FROM documents WHERE document_id = ?",
            (document_id,)
        ).fetchone()

        if existing:
            connection.execute(

                #update documents

                (title, now, document_id)
            )

            return {
                "document_id": document_id,
                "is_new": False
            }

        connection.execute(
            """
            INSERT INTO documents
            (document_id, title, url, status, first_seen_at, last_seen_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (document_id, title, normalized_url, "discovered", now, now)
        )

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
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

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
    now = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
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

    created = 0

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("BEGIN IMMEDIATE")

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

            # Only process Lancaster University's own website.
            if hostname not in ("lancaster.ac.uk", "www.lancaster.ac.uk"):
                continue

            event = build_document_discovered_event(
                document_id, title, url
            )

            now = datetime.now(timezone.utc).isoformat()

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
