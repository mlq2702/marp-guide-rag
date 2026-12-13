import sqlite3
import pytest

from db import get_version_pages, init_db, save_version, version_exists


def make_conn():
    # ":memory:" = a throwaway database that only lives in RAM, so tests never touch real data
    conn = sqlite3.connect(":memory:")
    init_db(conn)
    return conn


def test_version_not_found_initially():
    # a brand-new empty database should not know any version
    assert not version_exists(make_conn(), "doc1", "hashA")


def test_save_version_stores_document_and_pages():
    conn = make_conn()
    save_version(conn, "doc1", "hashA", "Title", "http://x/y.pdf", [(1, "a"), (2, "b")])
    assert version_exists(conn, "doc1", "hashA")
    count = conn.execute("SELECT COUNT(*) FROM pages WHERE document_id='doc1'").fetchone()[0]
    assert count == 2  # both pages were stored


def test_same_document_can_have_several_versions():
    # a changed PDF (different hash) must be saved as a NEW version, the old one stays
    conn = make_conn()
    save_version(conn, "doc1", "hashA", "T", "u", [(1, "old text")])
    save_version(conn, "doc1", "hashB", "T", "u", [(1, "new text")])
    assert get_version_pages(conn, "doc1", "hashA")["pages"][0]["text"] == "old text"
    assert get_version_pages(conn, "doc1", "hashB")["pages"][0]["text"] == "new text"


def test_get_version_pages_matches_api_contract():
    # the output must have exactly the shape in docs/api-contracts.md, pages in order
    conn = make_conn()
    save_version(conn, "doc1", "hashA", "Title", "http://x/y.pdf", [(2, "b"), (1, "a")])
    result = get_version_pages(conn, "doc1", "hashA")
    assert result["document_id"] == "doc1"
    assert result["content_hash"] == "hashA"
    assert result["title"] == "Title"
    assert result["url"] == "http://x/y.pdf"
    assert result["pages"] == [{"page_number": 1, "text": "a"},
                               {"page_number": 2, "text": "b"}]  # sorted by page number


def test_get_version_pages_unknown_returns_none():
    # asking for something that doesn't exist returns None (the API will turn this into a 404)
    assert get_version_pages(make_conn(), "nope", "nope") is None

def test_empty_pages_can_be_saved(monkeypatch):
    conn = make_conn()

    save_version(conn, "doc1", "hashA", "Title", "url", [])

    result = get_version_pages(conn, "doc1", "hashA")

    assert result is not None
    assert result["pages"] == []

def test_pages_cannot_reference_unknown_version():
    conn = make_conn()
    conn.execute("PRAGMA foreign_keys = ON")

    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO pages VALUES (?, ?, ?, ?)",
            ("unknown-doc", "unknown-hash", 1, "Some text")
        )

def test_get_conn_enables_foreign_keys(tmp_path):
    from db import get_conn

    conn = get_conn(str(tmp_path / "test.db"))

    result = conn.execute("PRAGMA foreign_keys").fetchone()[0]

    assert result == 1

    conn.close()