
import json
import logging
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException  
from db import get_conn, get_version_pages, init_db
import threading
from consumer import run_consumer

class JsonFormatter(logging.Formatter):
    """Write each log line as JSON, so logs are easy to read and search later."""
    def format(self, record):
        return json.dumps({
            "time": self.formatTime(record),
            "level": record.levelname,
            "service": "extraction-service", 
            "message": record.getMessage(),
        })


_handler = logging.StreamHandler(sys.stdout)   
_handler.setFormatter(JsonFormatter())
logging.basicConfig(level=logging.INFO, handlers=[_handler])


@asynccontextmanager
async def lifespan(app):
    """Code that runs once when the service starts."""
    conn = get_conn()
    init_db(conn)    
    conn.close()
    threading.Thread(target=run_consumer, daemon=True).start()   # listen to RabbitMQ in the background
    yield         

app = FastAPI(title="Extraction Service", lifespan=lifespan)

@app.get("/health")

def health():
    """Used by Docker and by people to check the service is alive."""
    return {"status": "ok", "service": "extraction-service"}


@app.get("/documents/{document_id}/contents/{content_hash}/pages")
def get_pages(document_id: str, content_hash: str):
    """Used by the Indexing service to fetch the extracted text (see docs/api-contracts.md)."""
    conn = get_conn()
    try:
        result = get_version_pages(conn, document_id, content_hash)
    finally:
        conn.close() 
    if result is None:  
        raise HTTPException(status_code=404, detail="Document or content hash not found")
    return result      