
import logging
from fastapi import FastAPI, HTTPException
from discovery import discover_pdfs
from uuid import uuid4
from storage import (
    list_documents,
    save_discovered_document,
    get_unpublished_events,
    mark_document_published
)
from publisher import (
    publish_event,
    build_discovery_requested_event
)

logger = logging.getLogger(__name__)

app = FastAPI()


def process_discovery():
    documents = discover_pdfs()

    new_documents = 0
    published = 0
    failed = 0

    for document in documents:
        result = save_discovered_document(
            document["title"],
            document["url"]
        )

        if result["is_new"]:
            new_documents += 1

    # send events that are still waiting
    for event in get_unpublished_events():
        try:
            publish_event(event)
            mark_document_published(
                event["payload"]["document_id"]
            )
            published += 1

        except Exception as error:
            failed += 1
            logger.error("Failed to publish event: %s", error)

    logger.info("Discovered %s PDFs", len(documents))
    logger.info("New documents: %s", new_documents)
    logger.info("Events published: %s", published)
    logger.info("Events failed: %s", failed)

    return failed


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents/discover", status_code=202)
def start_discovery():
    job_id = str(uuid4())
    event = build_discovery_requested_event(job_id)

    # send the discovery request to RabbitMQ
    try:
        publish_event(event)

    except Exception:
        logger.exception("Failed to queue discovery request")

        raise HTTPException(
            status_code=503,
            detail="Could not queue discovery request"
        )

    return {
        "job_id": job_id,
        "status": "accepted"
    }


@app.get("/documents")
def get_documents():
    documents = list_documents()

    return {"documents": documents}
