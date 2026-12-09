
from threading import Event, Thread
from unittest.mock import Mock

import pytest
import requests

import messaging
from health import create_health_server


def test_health_readiness_transitions():
    ready = Event()

    with create_health_server(ready, "127.0.0.1", 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        url = f"http://127.0.0.1:{server.server_port}/health"

        try:
            assert requests.get(url, timeout=2).status_code == 503

            ready.set()
            assert requests.get(url, timeout=2).status_code == 200

            ready.clear()
            assert requests.get(url, timeout=2).status_code == 503
        finally:
            server.shutdown()
            thread.join()


def test_consumer_failure_clears_readiness(monkeypatch):
    ready = Event()

    monkeypatch.setattr(messaging, "load_dotenv", Mock())
    monkeypatch.setattr(messaging, "SentenceTransformer", Mock())
    monkeypatch.setattr(messaging, "connect_qdrant", Mock())
    monkeypatch.setattr(messaging, "ensure_collection", Mock())

    monkeypatch.setenv("RABBITMQ_HOST", "localhost")
    monkeypatch.setenv("RABBITMQ_PORT", "5672")
    monkeypatch.setenv("RABBITMQ_USER", "test-user")
    monkeypatch.setenv("RABBITMQ_PASSWORD", "test-password")
    monkeypatch.setenv("RABBITMQ_VHOST", "/")

    connection = Mock()
    channel = connection.channel.return_value

    monkeypatch.setattr(
        messaging.pika, "BlockingConnection",
        Mock(return_value=connection)
    )

    def consume():
        assert ready.is_set()
        raise RuntimeError("Consumer failed")

    channel.start_consuming.side_effect = consume

    with pytest.raises(RuntimeError, match="Consumer failed"):
        messaging.start_consumer(ready)

    assert not ready.is_set()
    connection.close.assert_called_once()
