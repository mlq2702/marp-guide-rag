from fastapi import FastAPI, BackgroundTasks
from discovery import discover_pdfs
from uuid import uuid4
from storage import list_documents, save_document

app = FastAPI()


def process_discovery():
    documents = discover_pdfs()

    for document in documents:
        save_document(
            document["title"],
            document["url"]
        )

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
