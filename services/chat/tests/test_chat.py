from unittest.mock import Mock

from fastapi.testclient import TestClient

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
