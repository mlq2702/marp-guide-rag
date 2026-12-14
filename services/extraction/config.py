#All settings in one place. Values come from environment variables .env /docker compose
import os

RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.environ.get("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.environ.get("RABBITMQ_USER", "marp_app")
RABBITMQ_PASSWORD = os.environ.get("RABBITMQ_PASSWORD", "")
RABBITMQ_VHOST = os.environ.get("RABBITMQ_VHOST", "/")

# according to definitions.json:
EXCHANGE = "marp.events" # the "post office"
QUEUE = "extraction.documents" # our mailbox (receives document.discovered)
ROUTING_KEY_EXTRACTED = "document.extracted"  #address we use when announcing we're done
ROUTING_KEY_FAILED = "document.extraction.failed"

DB_PATH = os.environ.get("DB_PATH", "data/extraction.db")