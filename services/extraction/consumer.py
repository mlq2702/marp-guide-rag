import json
import logging
import time
import pika
import config
from db import get_conn
from handler import handle_event

log = logging.getLogger("extraction")
def run_consumer():
    while True:  # if RabbitMQ isn't ready yet (or drops), wait and try again
        try:
            params = pika.ConnectionParameters(
                host=config.RABBITMQ_HOST,          # "localhost" on your Mac, "rabbitmq" in Docker
                port=config.RABBITMQ_PORT,
                virtual_host=config.RABBITMQ_VHOST,
                credentials=pika.PlainCredentials(
                    config.RABBITMQ_USER, config.RABBITMQ_PASSWORD),
                heartbeat=600,  # downloading big PDFs can take a while; don't get disconnected
            )
            connection = pika.BlockingConnection(params)
            channel = connection.channel()
            channel.basic_qos(prefetch_count=1)  # take one message at a time

            def publish(event):
                """Send an event (e.g. DocumentExtracted) to the shared exchange."""
                channel.basic_publish(
                    exchange=config.EXCHANGE,                  # "marp.events"
                    routing_key=config.ROUTING_KEY_EXTRACTED,  # "document.extracted"
                    body=json.dumps(event),
                    properties=pika.BasicProperties(
                        content_type="application/json",
                        delivery_mode=2,  # 2 = save the message to disk, so it survives a restart
                    ),
                )

            def on_message(ch, method, properties, body):
                """Runs once for every message that arrives in our queue."""
                conn = get_conn()
                try:
                    event = json.loads(body)
                    log.info("received %s event_id=%s correlation_id=%s",
                             event.get("eventType"), event.get("eventId"),
                             event.get("correlationId"))
                    result = handle_event(event, conn, publish)
                    log.info("result=%s", result)
                    ch.basic_ack(method.delivery_tag)  # tell RabbitMQ "done, remove it"
                except Exception:
                    log.exception("failed to process message")
                    # First failure: put it back for one retry. Second failure: drop it.
                    ch.basic_nack(method.delivery_tag, requeue=not method.redelivered)
                finally:
                    conn.close()

            channel.basic_consume(queue=config.QUEUE, on_message_callback=on_message)
            log.info("waiting for messages on queue %s", config.QUEUE)
            channel.start_consuming()   # blocks here and keeps listening
        except pika.exceptions.AMQPError:
            log.warning("RabbitMQ problem, retrying in 5 seconds")
            time.sleep(5)