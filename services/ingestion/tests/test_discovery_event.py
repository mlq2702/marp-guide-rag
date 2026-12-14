
import json
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

import main
import consumer
import publisher


def test_discovery_event_schema():
    event = publisher.build_discovery_requested_event("test-job")

    assert event["eventType"] == "DocumentDiscoveryRequested"
    assert event["source"] == "ingestion"
    assert event["version"] == 1
    assert event["eventId"]
    assert event["timestamp"]
    assert event["payload"]["job_id"] == "test-job"


def test_event_routing():
    assert publisher.ROUTING_KEYS["DocumentDiscovered"] == (
        "document.discovered"
    )

    assert publisher.ROUTING_KEYS["DocumentDiscoveryRequested"] == (
        "discovery.requested"
    )


def test_discovery_endpoint(monkeypatch):
    publish = Mock(return_value=True)
    monkeypatch.setattr(main, "publish_event", publish)

    client = TestClient(main.app)
    response = client.post("/documents/discover")

    assert response.status_code == 202
    assert response.json()["status"] == "accepted"

    publish.assert_called_once()

    event = publish.call_args.args[0]

    assert event["eventType"] == "DocumentDiscoveryRequested"
    assert event["payload"]["job_id"] == response.json()["job_id"]


def test_discovery_endpoint_failure(monkeypatch):
    monkeypatch.setattr(
        main,
        "publish_event",
        Mock(side_effect=ConnectionError("RabbitMQ unavailable"))
    )

    client = TestClient(main.app)
    response = client.post("/documents/discover")

    assert response.status_code == 503


def test_discovery_consumer(monkeypatch):
    process = Mock(return_value=0)
    monkeypatch.setattr(consumer, "process_discovery", process)

    channel = Mock()
    method = Mock(delivery_tag=1)

    event = publisher.build_discovery_requested_event("test-job")

    consumer.handle_discovery_request(
        channel, method, None, json.dumps(event).encode()
    )

    process.assert_called_once()
    channel.basic_ack.assert_called_once_with(delivery_tag=1)
    channel.basic_nack.assert_not_called()


def test_invalid_discovery_event(monkeypatch):
    process = Mock()
    monkeypatch.setattr(consumer, "process_discovery", process)

    channel = Mock()
    method = Mock(delivery_tag=1)

    consumer.handle_discovery_request(
        channel, method, None, b"invalid message"
    )

    channel.basic_reject.assert_called_once_with(
        delivery_tag=1,
        requeue=False
    )

    process.assert_not_called()
    channel.basic_ack.assert_not_called()


def test_failed_discovery_job(monkeypatch):
    monkeypatch.setattr(
        consumer, "process_discovery", Mock(return_value=1)
    )

    channel = Mock()
    method = Mock(delivery_tag=1)

    event = publisher.build_discovery_requested_event("test-job")

    with pytest.raises(RuntimeError):
        consumer.handle_discovery_request(
            channel, method, None, json.dumps(event).encode()
        )

    channel.basic_nack.assert_called_once_with(
        delivery_tag=1,
        requeue=True
    )

    channel.basic_ack.assert_not_called()
