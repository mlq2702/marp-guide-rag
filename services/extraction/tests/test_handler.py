import sqlite3
import pytest
import extract
from db import init_db, version_exists
from handler import handle_event

# a sample incoming event, in the format from docs/event-schemas.md
EVENT = {
    "eventType": "DocumentDiscovered",
    "eventId": "evt-001",
    "timestamp": "2026-11-07T10:00:00Z",
    "source": "ingestion",
    "version": 1,
    "payload": {"document_id": "marp-001", "title": "Academic Stuff",
                "url": "http://example.com/a.pdf"},
}


def make_conn():
    conn = sqlite3.connect(":memory:")  # throwaway database for the test
    init_db(conn)
    return conn


def fake_pdf(monkeypatch, content=b"pdf-v1", pages=None):
    """Pretend to download a PDF, so tests never touch the internet."""

    if pages is None:
        pages = [(1, "t1"), (2, "t2")]

    monkeypatch.setattr(extract, "download_pdf", lambda url: content)
    monkeypatch.setattr(extract, "extract_pages", lambda b: pages)


def test_new_document_is_saved_and_event_published(monkeypatch):
    fake_pdf(monkeypatch)
    conn, published = make_conn(), []           # `published` collects the events we "send"
    assert handle_event(EVENT, conn, published.append) == "extracted"
    event = published[0]
    assert event["eventType"] == "DocumentExtracted"
    assert event["source"] == "extraction"
    assert event["version"] == 1
    assert event["payload"]["document_id"] == "marp-001"
    assert event["payload"]["title"] == "Academic Stuff"
    assert version_exists(conn, "marp-001", event["payload"]["content_hash"])


def test_duplicate_message_is_skipped(monkeypatch):
    fake_pdf(monkeypatch)
    conn, published = make_conn(), []
    handle_event(EVENT, conn, published.append)
    assert handle_event(EVENT, conn, published.append) == "unchanged"  # second time: skipped
    assert len(published) == 1                  # and no second event was sent


def test_changed_pdf_creates_new_version(monkeypatch):
    conn, published = make_conn(), []
    fake_pdf(monkeypatch, content=b"pdf-v1")
    handle_event(EVENT, conn, published.append)
    fake_pdf(monkeypatch, content=b"pdf-v2")    # the PDF was updated on the website
    assert handle_event(EVENT, conn, published.append) == "extracted"
    assert len(published) == 2
    assert published[0]["payload"]["content_hash"] != published[1]["payload"]["content_hash"]


def test_correlation_id_is_passed_along_when_present(monkeypatch):
    fake_pdf(monkeypatch)
    published = []
    handle_event({**EVENT, "correlationId": "abc-123"}, make_conn(), published.append)
    assert published[0]["correlationId"] == "abc-123"


def test_other_event_types_are_ignored(monkeypatch):
    fake_pdf(monkeypatch)
    published = []
    result = handle_event({**EVENT, "eventType": "ChunksIndexed"}, make_conn(), published.append)
    assert result == "ignored"
    assert published == []


def test_download_failure_raises_and_publishes_nothing(monkeypatch):
    def boom(url):
        raise RuntimeError("download failed")
    monkeypatch.setattr(extract, "download_pdf", boom)
    published = []
    with pytest.raises(RuntimeError):
        handle_event(EVENT, make_conn(), published.append)
    assert published == []                      # nothing is announced if extraction failed

def test_empty_pdf_pages_are_handled(monkeypatch):
    fake_pdf(monkeypatch, pages=[])

    published = []

    result = handle_event(EVENT, make_conn(), published.append)

    assert result == "extracted"
    assert len(published) == 1