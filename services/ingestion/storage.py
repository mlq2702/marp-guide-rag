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
        connection.execute("BEGIN IMMEDIATE")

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

        # move old events to the documents table
        migrate_outbox(connection)


def migrate_outbox(connection):
    columns = connection.execute(
        "PRAGMA table_info(documents)"
    ).fetchall()

    column_names = [column[1] for column in columns]

    if "discovery_event" in column_names:
        return

    connection.execute(
        "ALTER TABLE documents ADD COLUMN discovery_event TEXT"
    )

    connection.execute(
        "ALTER TABLE documents ADD COLUMN event_published INTEGER DEFAULT 0"
    )

    old_table = connection.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name = 'outbox_events'
        """
    ).fetchone()

    if old_table is None:
        return

    events = connection.execute(
        """
        SELECT document_id, payload, status
        FROM outbox_events
        WHERE event_type = 'DocumentDiscovered'
        """
    ).fetchall()

    # move existing events to the documents table
    for document_id, payload, status in events:
        cursor = connection.execute(
            """
            UPDATE documents
            SET discovery_event = ?, event_published = ?
            WHERE document_id = ?
            AND discovery_event IS NULL
            """,
            (payload, int(status == "published"), document_id)
        )

        if cursor.rowcount != 1:
            raise RuntimeError("Could not migrate document event")


def list_documents():
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            "SELECT document_id, title, url, status FROM documents ORDER BY title"
        ).fetchall()

        return [dict(row) for row in rows]


def save_discovered_document(title, url):
    import json
    from publisher import build_document_discovered_event

    init_db()

    url = normalize_url(url)
    document_id = make_document_id(url)
    now = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute(
            """
            SELECT discovery_event FROM documents
            WHERE document_id = ?
            """,
            (document_id,)
        ).fetchone()

        # keep the existing event if there is one
        if existing and existing[0]:
            event = existing[0]
        else:
            event = json.dumps(
                build_document_discovered_event(
                    document_id, title, url
                )
            )

        # save the pdf and its event together
        connection.execute(
            """
            INSERT INTO documents (
                document_id, title, url, status,
                first_seen_at, last_seen_at,
                discovery_event, event_published
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            ON CONFLICT(document_id) DO UPDATE SET
                title = excluded.title,
                last_seen_at = excluded.last_seen_at,
                discovery_event = excluded.discovery_event
            """,
            (
                document_id, title, url, "discovered",
                now, now, event
            )
        )

    return {"document_id": document_id, "is_new": existing is None}


def get_unpublished_events():
    import json

    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        rows = connection.execute(
            """
            SELECT discovery_event FROM documents
            WHERE event_published = 0
            AND discovery_event IS NOT NULL
            """
        ).fetchall()

        return [json.loads(row[0]) for row in rows]


def mark_document_published(document_id):
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            UPDATE documents
            SET event_published = 1
            WHERE document_id = ?
            """,
            (document_id,)
        )

def mark_extraction_failed(document_id):
    init_db()

    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.execute(
            """
            UPDATE documents
            SET status = ?
            WHERE document_id = ?
            """,
            ("extraction_failed", document_id)
        )

        return cursor.rowcount == 1