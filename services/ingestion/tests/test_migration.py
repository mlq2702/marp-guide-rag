import json
import sqlite3

import storage
from publisher import build_document_discovered_event


def test_outbox_migration(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.db")

    title = "Test PDF"
    url = "https://example.com/test.pdf"
    document_id = storage.make_document_id(url)

    event = build_document_discovered_event(
        document_id, title, url
    )

    # create a database using the old structure
    with sqlite3.connect(storage.DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE documents (
                document_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE outbox_events (
                event_id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)

        connection.execute(
            "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?)",
            (document_id, title, url, "discovered", "test", "test")
        )

        connection.execute(
            "INSERT INTO outbox_events VALUES (?, ?, ?, ?, ?)",
            (
                event["eventId"],
                document_id,
                "DocumentDiscovered",
                json.dumps(event),
                "pending"
            )
        )

    # check that the old document and event are preserved
    storage.init_db()

    assert len(storage.list_documents()) == 1
    assert storage.get_unpublished_events() == [event]

    # check that running the migration again is safe
    storage.init_db()

    assert storage.get_unpublished_events() == [event]