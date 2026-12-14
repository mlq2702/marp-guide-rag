import json
import logging
import time
import pika
import config
from db import get_conn
from handler import handle_event, build_event

log = logging.getLogger("extraction")

def on_message(ch, method, properties, body, publish):
    conn = get_conn()

    try:
        event = json.loads(body)

        log.info(
            "received %s event_id=%s correlation_id=%s",
            event.get("eventType"),
            event.get("eventId"),
            event.get("correlationId")
        )

        result = handle_event(event, conn, publish)
        log.info("result=%s", result)

        ch.basic_ack(method.delivery_tag)

    except Exception:
        log.exception("failed to process message")

        if method.redelivered:
            try:
                event = json.loads(body)

                if event.get("eventType") == "DocumentDiscovered":
                    payload = event.get("payload", {})

                    failed_event = build_event(
                        "DocumentExtractionFailed",
                        {
                            "document_id": payload["document_id"]
                        }
                    )

                    ch.basic_publish(
                        exchange=config.EXCHANGE,
                        routing_key=config.ROUTING_KEY_FAILED,
                        body=json.dumps(failed_event),
                        properties=pika.BasicProperties(
                            content_type="application/json",
                            delivery_mode=2
                        ),
                        mandatory=True
                    )

                    ch.basic_ack(method.delivery_tag)

                else:
                    ch.basic_nack(method.delivery_tag, requeue=False)

            except Exception:
                log.exception("Failed to publish extraction failure event")
                ch.basic_nack(method.delivery_tag, requeue=True)

        else:
            ch.basic_nack(method.delivery_tag, requeue=True)

    finally:
        conn.close()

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
            channel.confirm_delivery()

            def publish(event):
                """Publish a DocumentExtracted event."""
                channel.basic_publish(
                    exchange=config.EXCHANGE,
                    routing_key=config.ROUTING_KEY_EXTRACTED,
                    body=json.dumps(event),
                    properties=pika.BasicProperties(
                        content_type="application/json",
                        delivery_mode=2,
                    ),
                    mandatory=True
                )



            channel.basic_consume(
                queue=config.QUEUE,
                on_message_callback=lambda ch, method, properties, body:
                    on_message(ch, method, properties, body, publish)
            )

            log.info("waiting for messages on queue %s", config.QUEUE)
            channel.start_consuming()

        except pika.exceptions.AMQPError:
            log.warning("RabbitMQ problem, retrying in 5 seconds")
            time.sleep(5)