import logging
from fastapi import FastAPI, BackgroundTasks
from discovery import discover_pdfs
from uuid import uuid4
from storage import list_documents, init_db, save_document_with_event
from outbox import publish_pending_events

logger = logging.getLogger(__name__)

app = FastAPI()


def process_discovery():
    documents = discover_pdfs()

    new_documents = 0

    for document in documents:
        title = document["title"]
        url = document["url"]

        result = save_document_with_event(title, url)

        if result["is_new"]:
            new_documents += 1

    publishing_result = publish_pending_events()

    logger.info("Discovered %s PDFs", len(documents))
    logger.info("New documents: %s", new_documents)
    logger.info("Events published: %s", publishing_result["published"])
    logger.info("Events failed: %s", publishing_result["failed"])


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents/discover", status_code=202)
def start_discovery(background_tasks: BackgroundTasks):
    job_id = str(uuid4())

    background_tasks.add_task(process_discovery)

    return {
        "job_id": job_id,
        "status": "accepted"
    }


@app.get("/documents")
def get_documents():
    documents = list_documents()

    return {"documents": documents}
