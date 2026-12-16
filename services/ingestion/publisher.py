import os
import json
import pika
from uuid import uuid4
from datetime import datetime, timezone

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "marp_app")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD")
RABBITMQ_VHOST = os.getenv("RABBITMQ_VHOST", "/")

EXCHANGE = "marp.events"

# routing key for each supported event
ROUTING_KEYS = {
    "DocumentDiscovered": "document.discovered",
    "DocumentDiscoveryRequested": "discovery.requested"
}


def build_document_discovered_event(document_id, title, url):
    event = {
        "eventType": "DocumentDiscovered",
        "eventId": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "ingestion",
        "version": 1,
        "payload": {
            "document_id": document_id,
            "title": title,
            "url": url
        }
    }
    return event


# create an event when discovery is requested
def build_discovery_requested_event(job_id):
    return {
        "eventType": "DocumentDiscoveryRequested",
        "eventId": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "ingestion",
        "version": 1,
        "payload": {
            "job_id": job_id
        }
    }


def publish_event(event):
    # select the routing key based on the event type
    routing_key = ROUTING_KEYS.get(event["eventType"])

    if routing_key is None:
        raise ValueError("Unsupported event type")

    if not RABBITMQ_PASSWORD:
        raise ValueError("RABBITMQ_PASSWORD is not configured")

    credentials = pika.PlainCredentials(
        RABBITMQ_USER,
        RABBITMQ_PASSWORD
    )

    parameters = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        virtual_host=RABBITMQ_VHOST,
        credentials=credentials,
        socket_timeout=5,
        blocked_connection_timeout=5
    )

    connection = pika.BlockingConnection(parameters)

    try:
        channel = connection.channel()

        # makes RabbitMQ confirm that it accepted the message.
        channel.confirm_delivery()

        # checks that the existing exchange is available.
        channel.exchange_declare(
            exchange=EXCHANGE,
            passive=True
        )

        message = json.dumps(event).encode("utf-8")

        channel.basic_publish(
            exchange=EXCHANGE,
            routing_key=routing_key,
            body=message,
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,
                message_id=event["eventId"]
            ),
            mandatory=True
        )

        return True

    finally:
        connection.close()
