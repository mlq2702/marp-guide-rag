
import json
import logging
import time
import pika

from main import process_discovery
from publisher import (
    RABBITMQ_HOST,
    RABBITMQ_PORT,
    RABBITMQ_USER,
    RABBITMQ_PASSWORD,
    RABBITMQ_VHOST
)

logger = logging.getLogger(__name__)

QUEUE = "ingestion.discovery"


# receive and process a discovery request
def handle_discovery_request(channel, method, properties, body):
    try:
        event = json.loads(body)

        if not isinstance(event, dict):
            raise ValueError("Invalid event")

        if event.get("eventType") != "DocumentDiscoveryRequested":
            raise ValueError("Unexpected event type")

        payload = event.get("payload")

        if not isinstance(payload, dict):
            raise ValueError("Invalid payload")

        job_id = payload.get("job_id")

        if not isinstance(job_id, str) or not job_id.strip():
            raise ValueError("Missing job ID")

    except (ValueError, UnicodeError) as error:
        logger.error("Invalid discovery request: %s", error)

        channel.basic_reject(
            delivery_tag=method.delivery_tag,
            requeue=False
        )
        return

    try:
        logger.info("Processing discovery job: %s", job_id)

        failed = process_discovery()

        if failed:
            raise RuntimeError("Discovery publishing failed")

    except Exception:
        logger.exception("Discovery job failed: %s", job_id)

        channel.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=True
        )
        raise

    # confirm that the job finished successfully
    channel.basic_ack(
        delivery_tag=method.delivery_tag
    )

    logger.info("Discovery job completed: %s", job_id)


# connect to RabbitMQ and listen for discovery requests
def run_consumer():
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
        heartbeat=600,
        socket_timeout=5,
        blocked_connection_timeout=5
    )

    connection = pika.BlockingConnection(parameters)

    try:
        channel = connection.channel()

        # check that the queue already exists
        channel.queue_declare(
            queue=QUEUE,
            passive=True
        )

        # process one discovery request at a time
        channel.basic_qos(prefetch_count=1)

        channel.basic_consume(
            queue=QUEUE,
            on_message_callback=handle_discovery_request,
            auto_ack=False
        )

        logger.info("Waiting for discovery requests")

        channel.start_consuming()

    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    try:
        run_consumer()

    except KeyboardInterrupt:
        logger.info("Discovery consumer stopped")

    except Exception:
        logger.exception("Discovery consumer failed")

        # wait before Docker restarts the worker
        time.sleep(5)
        raise
