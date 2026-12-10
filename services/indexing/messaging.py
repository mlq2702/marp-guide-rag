import os
import logging
from uuid import uuid4
from datetime import datetime, timezone
import pika
from dotenv import load_dotenv

import json

from sentence_transformers import SentenceTransformer
from vector_store import connect_qdrant, ensure_collection
from index_pipeline import index_document

logger = logging.getLogger(__name__)

#handling and acknowledging a received eventp
def handle_event(ch, method, properties, body, model, qdrant_client):

    try:
        event = json.loads(body.decode("utf-8"))

        if event["eventType"] != "DocumentExtracted":
            logger.warning("Unexpected event type: %s", event["eventType"])
            ch.basic_ack(delivery_tag=method.delivery_tag)
            return

        #obtaining specific data of the event
        payload = event["payload"]
        document_id = payload["document_id"]
        content_hash = payload["content_hash"]

        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Invalid document ID")

        if not isinstance(content_hash, str) or not content_hash.strip():
            raise ValueError("Invalid content hash")

    except (ValueError, KeyError, TypeError):
        logger.exception("Invalid event received")
        ch.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=False
        )
        return

    logger.info("Indexing document: %s", document_id)

    #processing delegated to indexing pipeline
    # Index the document and get the number of stored chunks
    try:
        chunk_count = index_document(
            document_id,
            content_hash,
            model,
            qdrant_client,
            os.environ["EXTRACTION_BASE_URL"]
        )

    except Exception:
        requeue = not method.redelivered

        logger.exception(
            "Indexing failed for document %s (requeue=%s)",
            document_id,
            requeue
        )

        ch.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=requeue
        )
        return

    #publish an event after indexing succeeds (implementing a third event, but it has no use yet)
    indexed_event = {
        "eventType": "ChunksIndexed",
        "eventId": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "indexing",
        "version": 1,
        "payload": {
            "document_id": document_id,
            "content_hash": content_hash,
            "chunk_count": chunk_count
        }
    }

    ch.basic_publish(
        exchange="marp.events",
        routing_key="chunks.indexed",
        body=json.dumps(indexed_event).encode("utf-8"),
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=2
        ),
        mandatory=True
    )

    logger.info("ChunksIndexed published: %s", chunk_count)

    #ACK the original event after processing and publishing
    ch.basic_ack(delivery_tag=method.delivery_tag)


def start_consumer(ready):
    #load environment variables, in this case credentials and connection parameters from the project root
    load_dotenv()

    # initializing all needed resources
    model= SentenceTransformer ("all-MiniLM-L6-v2")

    qdrant_client = connect_qdrant(os.getenv("QDRANT_URL", "http://localhost:6333"))
    ensure_collection(qdrant_client)

    credentials = pika.PlainCredentials(
        os.environ["RABBITMQ_USER"],
        os.environ["RABBITMQ_PASSWORD"]
    )

    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=os.environ["RABBITMQ_HOST"],
            port=int(os.environ["RABBITMQ_PORT"]),
            virtual_host=os.environ["RABBITMQ_VHOST"],
            credentials=credentials
        )
    )

    channel = connection.channel()
    #wait for RabbitMQ to confirm published events
    channel.confirm_delivery()

    #passing our model and qdrant client to the event handler (callback expects 4 parameters but event_handler has 6)
    def on_message(ch, method, properties, body):
        handle_event(ch, method, properties, body, model, qdrant_client)

    #to just receive only one unacknowledged message at a time
    channel.basic_qos(prefetch_count=1)
    
    #Listen to the assigned queue to indexing
    channel.basic_consume(
        queue="indexing.documents",
        on_message_callback=on_message
    )

    logger.info("Waiting for DocumentExtracted events...")

    ready.set()

    try:
        channel.start_consuming()
    finally:
        ready.clear()

        if connection.is_open:
            connection.close()
