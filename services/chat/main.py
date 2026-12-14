
import os
import logging
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

from citations import validate_citations, NO_SOURCE_ANSWER
from retrieval_client import retrieve_chunks, check_retrieval_health
from llm_client import generate_answer
from auth_routes import (
    router as auth_router,
    get_current_user,
    check_origin,
    get_allowed_origins
)
import auth_storage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger(__name__)

#loading environment
load_dotenv()

app = FastAPI(title="MARP Chat Service")

# allow trusted frontend addresses to communicate with Chat
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)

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
    conversation_id: str | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):
        if not value.strip():
            raise ValueError("Message cannot be empty")
        return value.strip()


# return the conversations belonging to the current user
@app.get("/conversations")
def conversations(user: dict = Depends(get_current_user)):
    return {
        "conversations": auth_storage.get_conversations(
            user["user_id"]
        )
    }


# return a specific conversation and its messages
@app.get("/conversations/{conversation_id}")
def conversation(
    conversation_id: str,
    user: dict = Depends(get_current_user)
):
    history = auth_storage.get_conversation(
        user["user_id"], conversation_id
    )

    if history is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return history


# handle authenticated chat requests and save the conversation
@app.post("/chat", dependencies=[Depends(check_origin)])
def chat(
    request: ChatRequest,
    user: dict = Depends(get_current_user)
):
    user_id = user["user_id"]
    conversation_id = request.conversation_id

    if conversation_id is not None:
        if not auth_storage.owns_conversation(
            user_id, conversation_id
        ):
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

    result = generate_chat_response(request)

    if conversation_id is None:
        conversation_id = auth_storage.create_conversation(
            user_id, request.message[:80]
        )

    saved = auth_storage.save_message(
        user_id,
        conversation_id,
        request.message,
        result["answer"],
        result["citations"]
    )

    if not saved:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    result["conversation_id"] = conversation_id

    return result


def generate_chat_response(request: ChatRequest):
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
