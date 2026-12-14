
import json
from pathlib import Path

import pika
from fastapi.testclient import TestClient


def test_discovery_with_real_rabbitmq(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2]

    monkeypatch.syspath_prepend(
        str(root / "services" / "ingestion")
    )

    import main
    import publisher
    import consumer
    import storage

    # use a temporary database
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.db")

    # use the isolated test broker
    monkeypatch.setattr(publisher, "RABBITMQ_HOST", "127.0.0.1")
    monkeypatch.setattr(publisher, "RABBITMQ_PORT", 15673)
    monkeypatch.setattr(publisher, "RABBITMQ_USER", "integration_test")
    monkeypatch.setattr(publisher, "RABBITMQ_PASSWORD", "integration_test")
    monkeypatch.setattr(publisher, "RABBITMQ_VHOST", "/")

    # use a sample document instead of accessing the website
    monkeypatch.setattr(main, "discover_pdfs", lambda: [
        {
            "title": "Test MARP PDF",
            "url": "https://example.com/marp.pdf"
        }
    ])

    definitions = json.loads(
        (root / "infra/rabbitmq/definitions.json").read_text()
    )

    credentials = pika.PlainCredentials(
        "integration_test", "integration_test"
    )

    parameters = pika.ConnectionParameters(
        host="127.0.0.1",
        port=15673,
        credentials=credentials
    )

    with pika.BlockingConnection(parameters) as connection:
        channel = connection.channel()

        channel.exchange_declare(
            exchange=publisher.EXCHANGE,
            exchange_type="topic",
            durable=True
        )

        queues = {}

        # use the existing routing configuration
        for binding in definitions["bindings"]:
            if binding["destination"] not in (
                consumer.QUEUE, "extraction.documents"
            ):
                continue

            queue = channel.queue_declare(
                queue="",
                exclusive=True,
                auto_delete=True
            ).method.queue

            channel.queue_bind(
                exchange=binding["source"],
                queue=queue,
                routing_key=binding["routing_key"]
            )

            queues[binding["destination"]] = queue

        discovery_queue = queues[consumer.QUEUE]
        extraction_queue = queues["extraction.documents"]

        client = TestClient(main.app)

        # trigger discovery twice to check duplicate prevention
        for attempt in range(2):
            response = client.post("/documents/discover")

            assert response.status_code == 202

            method, properties, body = channel.basic_get(
                queue=discovery_queue,
                auto_ack=False
            )

            assert method is not None

            event = json.loads(body)

            assert event["eventType"] == "DocumentDiscoveryRequested"
            assert event["payload"]["job_id"] == response.json()["job_id"]

            # process the actual message received from RabbitMQ
            consumer.handle_discovery_request(
                channel, method, properties, body
            )

            assert len(storage.list_documents()) == 1

            method, properties, body = channel.basic_get(
                queue=extraction_queue,
                auto_ack=True
            )

            if attempt == 0:
                assert method is not None

                event = json.loads(body)

                assert event["eventType"] == "DocumentDiscovered"
                assert event["payload"]["title"] == "Test MARP PDF"
            else:
                # the same document should not be published again
                assert method is None

            assert storage.get_unpublished_events() == []
