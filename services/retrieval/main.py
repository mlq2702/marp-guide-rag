from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator
from sentence_transformers import SentenceTransformer

from retriever import search_chunks
from vector_store import connect_qdrant

app = FastAPI (title="MARP Retrieval Service")

# intializing resources when the service starts
model= SentenceTransformer("all-MiniLM-L6-v2")
client = connect_qdrant()

class SearchRequest(BaseModel):
    query: str
    top_k: int = Field (default=5, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value):
        if not value.strip():
            raise ValueError("Query is empty")
        return value.strip()

@app.post("/search")
def search(request: SearchRequest):

    results= search_chunks(request.query, model, client, request.top_k)

    return {"results": results}