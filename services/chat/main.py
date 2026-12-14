import os
import logging
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

from citations import validate_citations, NO_SOURCE_ANSWER
from retrieval_client import retrieve_chunks, check_retrieval_health
from llm_client import generate_answer
from auth_routes import router as auth_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger(__name__)

#loading environment
load_dotenv()

app = FastAPI(title="MARP Chat Service")
app.include_router(auth_router)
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
                "answer": NO_SOURCE_ANSWER,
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

    #validate the answer and build citations from retrieved metadata
    validated = validate_citations(answer, chunks)

    if validated is None:
        logger.info("Answer could not be grounded in retrieved sources")

        return {
            "answer": NO_SOURCE_ANSWER,
            "citations": []
        }

    answer, citations = validated

    logger.info("Answer generated with %d citations", len(citations))

    return {"answer": answer, "citations": citations}
