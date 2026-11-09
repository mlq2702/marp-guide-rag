
import re
import requests
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

from retrieval_client import retrieve_chunks
from llm_client import generate_answer

#loading environment variables from the project root
project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")

app = FastAPI(title="MARP Chat Service")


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
        chunks = retrieve_chunks(request.message)

        if not chunks:
            return {
                "answer": "I couldn't find relevant information.",
                "citations": []
            }

        # Generate an answer based on the retrieved chunks
        answer = generate_answer(request.message, chunks)

    except requests.RequestException as error:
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

    return {"answer": answer, "citations": citations}
