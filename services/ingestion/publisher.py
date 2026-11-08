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
ROUTING_KEY = "document.discovered"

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