import os
import logging
import re
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

from retrieval_client import retrieve_chunks, check_retrieval_health
from llm_client import generate_answer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger(__name__)

#loading environment
load_dotenv()

app = FastAPI(title="MARP Chat Service")
@app.get("/health")
def health():
    if (
        not os.getenv("OPENROUTER_API_KEY", "").strip()
        or not os.getenv("OPENROUTER_MODEL", "").strip()
    ):
        raise HTTPException(
            status_code=503,
            detail="LLM configuration missing"
        )

    try:
        ready = check_retrieval_health()
    except requests.RequestException:
        ready = False

    if not ready:
        raise HTTPException(
            status_code=503,
            detail="Retrieval unavailable"
        )

    return {"status": "ok", "service": "chat-service"}


class ChatRequest(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):
        if not value.strip():
            raise ValueError("Message cannot be empty")
        return value.strip()


@app.post("/chat")
def chat(request: ChatRequest):
    try:
        #request relevant document chunks from Retrieval
        chunks = retrieve_chunks(request.message, top_k=10)
        logger.info("Retrieved %d chunks", len(chunks))

        if not chunks:
            logger.info("No relevant chunks found")
            return {
                "answer": "I couldn't find relevant information.",
                "citations": []
            }

        # Generate an answer based on the retrieved chunks
        answer = generate_answer(request.message, chunks)

    except requests.RequestException as error:
        logger.error(
            "Chat dependency request failed: %s",
            type(error).__name__
        )
        raise HTTPException(
            status_code=503,
            detail="Retrieval or LLM service unavailable"
        ) from error

    #finding references like [1], [2], etc. in the generated answer
    cited_indices = sorted({
        int(n) for n in re.findall(r"\[(\d+)\]", answer)
        if 1 <= int(n) <= len(chunks)
    })

    # citations using the original document metadata
    citations = [
        {
            "title": chunks[i - 1]["metadata"]["title"],
            "page_number": chunks[i - 1]["metadata"]["page_number"],
            "url": chunks[i - 1]["metadata"]["url"]
        }
        for i in cited_indices
    ]

    logger.info("Answer generated with %d citations", len(citations))

    return {"answer": answer, "citations": citations}
