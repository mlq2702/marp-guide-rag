import storage


def test_save_document(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.db")

    result = storage.save_discovered_document(
        "Test PDF",
        "https://example.com/test.pdf"
    )

    assert result["is_new"] is True
    assert len(storage.list_documents()) == 1
    assert len(storage.get_unpublished_events()) == 1


def test_duplicate_document(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.db")

    storage.save_discovered_document(
        "Test PDF",
        "https://example.com/test.pdf"
    )

    result = storage.save_discovered_document(
        "Test PDF",
        "https://example.com/test.pdf"
    )

    assert result["is_new"] is False
    assert len(storage.list_documents()) == 1
    assert len(storage.get_unpublished_events()) == 1


def test_publishing_status(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.db")

    result = storage.save_discovered_document(
        "Test PDF",
        "https://example.com/test.pdf"
    )

    storage.mark_document_published(result["document_id"])

    assert len(storage.get_unpublished_events()) == 0
