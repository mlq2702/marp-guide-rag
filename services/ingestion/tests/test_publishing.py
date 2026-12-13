from unittest.mock import Mock

import main
import storage


def test_successful_publishing(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.db")

    documents = [
        {
            "title": "Test PDF",
            "url": "https://example.com/test.pdf"
        }
    ]

    monkeypatch.setattr(
        main, "discover_pdfs", Mock(return_value=documents)
    )

    publisher = Mock(return_value=True)
    monkeypatch.setattr(main, "publish_event", publisher)

    main.process_discovery()

    publisher.assert_called_once()

    event = publisher.call_args.args[0]

    assert event["eventType"] == "DocumentDiscovered"
    assert event["payload"]["title"] == "Test PDF"
    assert len(storage.get_unpublished_events()) == 0

    # already published, so dont send it again
    main.process_discovery()

    publisher.assert_called_once()


def test_failed_publishing(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.db")

    documents = [
        {
            "title": "Test PDF",
            "url": "https://example.com/test.pdf"
        }
    ]

    monkeypatch.setattr(
        main, "discover_pdfs", Mock(return_value=documents)
    )

    publisher = Mock(
        side_effect=ConnectionError("RabbitMQ unavailable")
    )
    monkeypatch.setattr(main, "publish_event", publisher)

    main.process_discovery()

    events = storage.get_unpublished_events()

    assert len(events) == 1

    # try sending the same event again
    publisher = Mock(return_value=True)
    monkeypatch.setattr(main, "publish_event", publisher)

    main.process_discovery()

    publisher.assert_called_once_with(events[0])

    assert len(storage.get_unpublished_events()) == 0
