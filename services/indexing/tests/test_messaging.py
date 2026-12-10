import json
from unittest.mock import Mock

import pika
import pytest
import requests

import messaging


@pytest.fixture
def event_body():
    return json.dumps({
        "eventType": "DocumentExtracted",
        "payload": {
            "document_id": "doc-001",
            "content_hash": "hash-001"
        }
    }).encode("utf-8")


@pytest.fixture
def channel():
    return Mock()


@pytest.fixture
def delivery():
    return Mock(delivery_tag=1, redelivered=False)


def test_successful_indexing(
    monkeypatch, event_body, channel, delivery
):
    monkeypatch.setenv(
        "EXTRACTION_BASE_URL", "http://extraction:8000"
    )

    index = Mock(return_value=4)
    monkeypatch.setattr(messaging, "index_document", index)

    model = Mock()
    qdrant = Mock()

    messaging.handle_event(
        channel, delivery, None, event_body, model, qdrant
    )

    index.assert_called_once_with(
        "doc-001", "hash-001", model, qdrant,
        "http://extraction:8000"
    )

    channel.basic_publish.assert_called_once()
    published = channel.basic_publish.call_args.kwargs
    event = json.loads(published["body"])

    assert published["routing_key"] == "chunks.indexed"
    assert event["eventType"] == "ChunksIndexed"

    assert event["payload"] == {
        "document_id": "doc-001",
        "content_hash": "hash-001",
        "chunk_count": 4
    }

    channel.basic_ack.assert_called_once_with(delivery_tag=1)
    channel.basic_nack.assert_not_called()

    assert [call[0] for call in channel.method_calls] == [
        "basic_publish", "basic_ack"
    ]


@pytest.mark.parametrize("redelivered", [False, True])
def test_indexing_failure(
    monkeypatch, event_body, channel, delivery, redelivered
):
    monkeypatch.setenv(
        "EXTRACTION_BASE_URL", "http://extraction:8000"
    )

    delivery.redelivered = redelivered

    monkeypatch.setattr(
        messaging, "index_document",
        Mock(side_effect=requests.Timeout)
    )

    messaging.handle_event(
        channel, delivery, None, event_body, Mock(), Mock()
    )

    channel.basic_nack.assert_called_once_with(
        delivery_tag=1,
        requeue=not redelivered
    )

    channel.basic_ack.assert_not_called()
    channel.basic_publish.assert_not_called()


def test_invalid_event(monkeypatch, channel, delivery):
    index = Mock()
    monkeypatch.setattr(messaging, "index_document", index)

    messaging.handle_event(
        channel, delivery, None, b"invalid json", Mock(), Mock()
    )

    channel.basic_nack.assert_called_once_with(
        delivery_tag=1, requeue=False
    )

    index.assert_not_called()
    channel.basic_ack.assert_not_called()


def test_broker_failure(
    monkeypatch, event_body, channel, delivery
):
    monkeypatch.setenv(
        "EXTRACTION_BASE_URL", "http://extraction:8000"
    )

    monkeypatch.setattr(
        messaging, "index_document", Mock(return_value=4)
    )

    channel.basic_publish.side_effect = (
        pika.exceptions.AMQPConnectionError()
    )

    with pytest.raises(pika.exceptions.AMQPConnectionError):
        messaging.handle_event(
            channel, delivery, None, event_body, Mock(), Mock()
        )

    channel.basic_ack.assert_not_called()
    channel.basic_nack.assert_not_called()
