from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def resources(monkeypatch):
    model = Mock()
    qdrant = Mock()

    qdrant.collection_exists.return_value = True

    monkeypatch.setattr(
        main, "load_embedding_model", lambda: model
    )
    monkeypatch.setattr(
        main, "connect_qdrant", lambda: qdrant
    )

    return model, qdrant


@pytest.fixture
def client(resources):
    with TestClient(main.app) as client:
        yield client


def test_health_when_ready(client, resources):
    _, qdrant = resources

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "retrieval-service"
    }

    qdrant.collection_exists.assert_called_once_with(
        "marp_chunks_v2"
    )


def test_health_when_qdrant_unavailable(client, resources):
    _, qdrant = resources
    qdrant.collection_exists.side_effect = ConnectionError(
        "Qdrant unavailable"
    )

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "Qdrant unavailable"


def test_health_when_collection_missing(client, resources):
    _, qdrant = resources
    qdrant.collection_exists.return_value = False

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Vector collection unavailable"
    )


def test_health_when_model_missing(
    client, resources, monkeypatch
):
    _, qdrant = resources

    monkeypatch.setattr(main.app.state, "model", None)

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Retrieval resources not initialized"
    )

    qdrant.collection_exists.assert_not_called()


def test_search_uses_initialized_resources(
    client, resources, monkeypatch
):
    model, qdrant = resources

    search = Mock(return_value=[])
    monkeypatch.setattr(main, "search_chunks", search)

    response = client.post(
        "/search",
        json={"query": "What is MARP?", "top_k": 5}
    )

    assert response.status_code == 200
    assert response.json() == {"results": []}

    search.assert_called_once_with(
        "What is MARP?", model, qdrant, 5
    )


def test_qdrant_client_closed_on_shutdown(resources):
    _, qdrant = resources

    with TestClient(main.app):
        pass

    qdrant.close.assert_called_once()
