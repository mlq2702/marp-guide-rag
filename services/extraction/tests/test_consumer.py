import json
from unittest.mock import Mock

import consumer


def test_first_failure_requeues_message(monkeypatch):
    channel = Mock()
    method = Mock()
    method.redelivered = False
    method.delivery_tag = 1

    conn = Mock()
    monkeypatch.setattr(consumer, "get_conn", lambda: conn)

    def fail(*args):
        raise RuntimeError("Download failed")

    monkeypatch.setattr(consumer, "handle_event", fail)

    event = {"eventType": "DocumentDiscovered"}
    body = json.dumps(event).encode()

    consumer.on_message(channel, method, None, body, Mock())

    channel.basic_nack.assert_called_once_with(1, requeue=True)
    conn.close.assert_called_once()


def test_second_failure_publishes_failure_event(monkeypatch):
    channel = Mock()
    method = Mock()
    method.redelivered = True
    method.delivery_tag = 2

    conn = Mock()
    monkeypatch.setattr(consumer, "get_conn", lambda: conn)

    def fail(*args):
        raise RuntimeError("Download failed")

    monkeypatch.setattr(consumer, "handle_event", fail)

    event = {
        "eventType": "DocumentDiscovered",
        "payload": {"document_id": "marp-001"}
    }
    body = json.dumps(event).encode()

    consumer.on_message(channel, method, None, body, Mock())

    channel.basic_publish.assert_called_once()
    published_event = json.loads(
        channel.basic_publish.call_args.kwargs["body"]
    )

    assert published_event["eventType"] == "DocumentExtractionFailed"
    assert published_event["payload"]["document_id"] == "marp-001"

    channel.basic_ack.assert_called_once_with(2)
    conn.close.assert_called_once()


def test_failure_event_publish_error_requeues_message(monkeypatch):
    channel = Mock()
    channel.basic_publish.side_effect = RuntimeError("Publish failed")

    method = Mock()
    method.redelivered = True
    method.delivery_tag = 3

    conn = Mock()
    monkeypatch.setattr(consumer, "get_conn", lambda: conn)

    def fail(*args):
        raise RuntimeError("Download failed")

    monkeypatch.setattr(consumer, "handle_event", fail)

    event = {
        "eventType": "DocumentDiscovered",
        "payload": {"document_id": "marp-001"}
    }
    body = json.dumps(event).encode()

    consumer.on_message(channel, method, None, body, Mock())

    channel.basic_nack.assert_called_once_with(3, requeue=True)
    channel.basic_ack.assert_not_called()
    conn.close.assert_called_once()