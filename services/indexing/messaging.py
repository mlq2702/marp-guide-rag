import os
from pathlib import Path

import pika
from dotenv import load_dotenv

import json

#handling and acknowledging a received event
def handle_event(ch, method, properties, body):
    event = json.loads(body.decode("utf-8"))

    if event["eventType"] != "DocumentExtracted":
        print("Unexpected event type:", event["eventType"])
        ch.basic_ack(delivery_tag=method.delivery_tag)
        return

    #obtaining specific data of the event
    payload = event["payload"]
    document_id = payload["document_id"]
    content_hash = payload["content_hash"]

    print("Document ID:", document_id)
    print("Content hash:", content_hash)

    #For now, I just acknowledge after reading the event (testing purposes), we would use fetch_document_pages
    ch.basic_ack(delivery_tag=method.delivery_tag)


def start_consumer():
    #load environment variables, in this case credentials and connection parameters from the project root
    project_root = Path(__file__).resolve().parents[2]
    load_dotenv(project_root / ".env")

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

    #Listen to the assigned queue to indexing
    channel.basic_consume(
        queue="indexing.documents",
        on_message_callback=handle_event
    )

    print("Waiting for DocumentExtracted events...")
    try:
        channel.start_consuming()
    finally:
        if connection.is_open:
            connection.close()
