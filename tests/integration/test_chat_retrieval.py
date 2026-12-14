import socket
import time
from pathlib import Path
from threading import Thread
from unittest.mock import Mock

import uvicorn
from fastapi.testclient import TestClient


def test_chat_retrieval_http_integration(monkeypatch, tmp_path):
    from services.retrieval import main as retrieval_main

    chat_directory = (
        Path(__file__).resolve().parents[2]
        / "services" / "chat"
    )

    monkeypatch.syspath_prepend(str(chat_directory))

    from services.chat import main as chat_main

    # use a separate database for authentication testing
    monkeypatch.setattr(
        chat_main.auth_storage,
        "DB_PATH",
        tmp_path / "auth.db"
    )

    monkeypatch.setenv("AUTH_COOKIE_SECURE", "false")

    question = "How can students appeal?"

    chunks = [
        {
            "chunk_id": "1",
            "score": 0.9,
            "text": "Students may submit an academic appeal.",
            "metadata": {
                "document_id": "doc-1",
                "content_hash": "hash-1",
                "title": "Academic Regulations",
                "page_number": 3,
                "url": "https://example.com/regulations.pdf"
            }
        },
        {
            "chunk_id": "2",
            "score": 0.8,
            "text": "Appeals must follow the specified procedures.",
            "metadata": {
                "document_id": "doc-2",
                "content_hash": "hash-2",
                "title": "Appeal Procedures",
                "page_number": 5,
                "url": "https://example.com/appeals.pdf"
            }
        }
    ]

    model = Mock()
    qdrant = Mock()
    search = Mock(return_value=chunks)

    monkeypatch.setattr(
        retrieval_main, "load_embedding_model", lambda: model
    )
    monkeypatch.setattr(
        retrieval_main, "connect_qdrant", lambda: qdrant
    )
    monkeypatch.setattr(
        retrieval_main, "search_chunks", search
    )

    answer = (
        "Students may submit an academic appeal [1] "
        "following the specified procedures [2]."
    )

    generate = Mock(return_value=answer)

    monkeypatch.setattr(
        chat_main, "generate_answer", generate
    )

    #starts the real Retrieval HTTP server on an available port
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]

        monkeypatch.setenv(
            "RETRIEVAL_BASE_URL", f"http://127.0.0.1:{port}"
        )

        server = uvicorn.Server(
            uvicorn.Config(
                retrieval_main.app,
                log_level="warning"
            )
        )

        thread = Thread(
            target=server.run,
            kwargs={"sockets": [listener]},
            daemon=True
        )

        thread.start()

        try:
            #waits for the server to become ready
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)

            assert server.started

            #sending a request to the actual Chat endpoint
            with TestClient(chat_main.app) as client:
                # create and authenticate a test user
                credentials = {
                    "email": "integration@example.com",
                    "password": "TestPassword123"
                }

                registration = client.post(
                    "/auth/register", json=credentials
                )

                assert registration.status_code == 201

                login = client.post(
                    "/auth/login", json=credentials
                )

                assert login.status_code == 200

                response = client.post(
                    "/chat",
                    json={"message": question}
                )

            assert response.status_code == 200

            result = response.json()
            conversation_id = result.pop("conversation_id")

            assert conversation_id

            assert result == {
                "answer": answer,
                "citations": [
                    {
                        "title": "Academic Regulations",
                        "page_number": 3,
                        "url": "https://example.com/regulations.pdf"
                    },
                    {
                        "title": "Appeal Procedures",
                        "page_number": 5,
                        "url": "https://example.com/appeals.pdf"
                    }
                ]
            }

            search.assert_called_once_with(
                question, model, qdrant, 10
            )

            generate.assert_called_once_with(
                question, chunks
            )

        finally:
            server.should_exit = True
            thread.join(timeout=5)

            assert not thread.is_alive()