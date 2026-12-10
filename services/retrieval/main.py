import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from retriever import search_chunks, COLLECTION_NAME
from vector_store import connect_qdrant

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger(__name__)


def load_embedding_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("all-MiniLM-L6-v2")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = load_embedding_model()
    app.state.client = connect_qdrant()

    try:
        yield
    finally:
        app.state.client.close()


app = FastAPI(
    title="MARP Retrieval Service",
    lifespan=lifespan
)


@app.get("/health")
def health(request: Request):
    model = getattr(request.app.state, "model", None)
    client = getattr(request.app.state, "client", None)

    if model is None or client is None:
        raise HTTPException(
            status_code=503,
            detail="Retrieval resources not initialized"
        )

    try:
        collection_exists = client.collection_exists(
            COLLECTION_NAME
        )
    except Exception:
        logger.exception("Qdrant health check failed")

        raise HTTPException(
            status_code=503,
            detail="Qdrant unavailable"
        )

    if not collection_exists:
        raise HTTPException(
            status_code=503,
            detail="Vector collection unavailable"
        )

    return {"status": "ok", "service": "retrieval-service"}


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value):
        if not value.strip():
            raise ValueError("Query is empty")
        return value.strip()


@app.post("/search")
def search(request: SearchRequest, http_request: Request):

    logger.info("Search requested with top_k=%d", request.top_k)

    results = search_chunks(
        request.query,
        http_request.app.state.model,
        http_request.app.state.client,
        request.top_k
    )
    
    logger.info("Search returned %d chunks", len(results))

    return {"results": results}
