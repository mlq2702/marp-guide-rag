from unittest.mock import Mock
import pytest

from fastapi.testclient import TestClient
from citations import NO_SOURCE_ANSWER
import main


def test_chat_retrieves_ten_chunks_and_returns_citations(monkeypatch):
    chunks = [
        {
            "text": "Students may submit an academic appeal.",
            "chunk_id": "chunk-1",
            "score": 0.85,
            "metadata": {
                "document_id": "document-1",
                "content_hash": "hash-1",
                "title": "Academic Regulations",
                "page_number": 12,
                "url": "https://example.com/regulations.pdf"
            }
        }
    ]

    answer = "Students may submit an academic appeal [1]."

    retrieve = Mock(return_value=chunks)
    generate = Mock(return_value=answer)

    monkeypatch.setattr(main, "retrieve_chunks", retrieve)
    monkeypatch.setattr(main, "generate_answer", generate)

    with TestClient(main.app) as client:
        response = client.post(
            "/chat",
            json={"message": "Can students submit an appeal?"}
        )

    retrieve.assert_called_once_with(
        "Can students submit an appeal?", top_k=10
    )

    generate.assert_called_once_with(
        "Can students submit an appeal?", chunks
    )

    assert response.status_code == 200

    assert response.json() == {
        "answer": answer,
        "citations": [
            {
                "title": "Academic Regulations",
                "page_number": 12,
                "url": "https://example.com/regulations.pdf"
            }
        ]
    }

@pytest.fixture
def supporting_chunks():
    return [
        {
            "text": "Students may submit an academic appeal.",
            "chunk_id": "chunk-1",
            "score": 0.85,
            "metadata": {
                "document_id": "document-1",
                "content_hash": "hash-1",
                "title": "Academic Regulations",
                "page_number": 12,
                "url": "https://example.com/academic.pdf"
            }
        },
        {
            "text": "Appeals must follow the specified procedures.",
            "chunk_id": "chunk-2",
            "score": 0.75,
            "metadata": {
                "document_id": "document-2",
                "content_hash": "hash-2",
                "title": "Appeal Procedures",
                "page_number": 4,
                "url": "https://example.com/appeals.pdf"
            }
        }
    ]


def test_chat_returns_two_supporting_citations(
    monkeypatch, supporting_chunks
):
    answer = (
        "Students may submit an academic appeal [1] "
        "following the specified procedures [2]."
    )

    monkeypatch.setattr(
        main, "retrieve_chunks",
        Mock(return_value=supporting_chunks)
    )

    monkeypatch.setattr(
        main, "generate_answer",
        Mock(return_value=answer)
    )

    with TestClient(main.app) as client:
        response = client.post(
            "/chat",
            json={"message": "How can students appeal?"}
        )

    assert response.status_code == 200
    assert response.json() == {
        "answer": answer,
        "citations": [
            {
                "title": "Academic Regulations",
                "page_number": 12,
                "url": "https://example.com/academic.pdf"
            },
            {
                "title": "Appeal Procedures",
                "page_number": 4,
                "url": "https://example.com/appeals.pdf"
            }
        ]
    }


def test_chat_skips_llm_when_no_chunks_found(monkeypatch):
    retrieve = Mock(return_value=[])
    generate = Mock()

    monkeypatch.setattr(main, "retrieve_chunks", retrieve)
    monkeypatch.setattr(main, "generate_answer", generate)

    with TestClient(main.app) as client:
        response = client.post(
            "/chat",
            json={"message": "What is the weather today?"}
        )

    assert response.status_code == 200
    assert response.json() == {
        "answer": NO_SOURCE_ANSWER,
        "citations": []
    }

    generate.assert_not_called()


@pytest.mark.parametrize("answer", [
    "NO_SOURCE_FOUND",
    "Students may appeal [1] under these conditions [99]."
])
def test_chat_rejects_ungrounded_answers(
    monkeypatch, supporting_chunks, answer
):
    monkeypatch.setattr(
        main, "retrieve_chunks",
        Mock(return_value=supporting_chunks)
    )

    monkeypatch.setattr(
        main, "generate_answer",
        Mock(return_value=answer)
    )

    with TestClient(main.app) as client:
        response = client.post(
            "/chat",
            json={"message": "How can students appeal?"}
        )

    assert response.status_code == 200
    assert response.json() == {
        "answer": NO_SOURCE_ANSWER,
        "citations": []
    }

