from fastapi import FastAPI, BackgroundTasks
from discovery import discover_pdfs
from uuid import uuid4

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents/discover", status_code=202)
def start_discovery(background_tasks: BackgroundTasks):
    job_id = str(uuid4())

    background_tasks.add_task(discover_pdfs)

    return {
        "job_id": job_id,
        "status": "accepted"
    }
