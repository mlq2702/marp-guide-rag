from unittest.mock import Mock

import pytest
import requests
from fastapi.testclient import TestClient

import retrieval_client
from main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "test-model")
    monkeypatch.setenv(
        "RETRIEVAL_BASE_URL", "http://retrieval:8000"
    )
    return TestClient(app)


def test_health_when_ready(client, monkeypatch):
    get = Mock(return_value=Mock(status_code=200))
    monkeypatch.setattr(retrieval_client.requests, "get", get)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "chat-service"
    }

    get.assert_called_once_with(
        "http://retrieval:8000/health", timeout=2
    )


def test_health_when_retrieval_unhealthy(client, monkeypatch):
    monkeypatch.setattr(
        retrieval_client.requests,
        "get",
        Mock(return_value=Mock(status_code=503))
    )

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "Retrieval unavailable"


def test_health_when_retrieval_times_out(client, monkeypatch):
    monkeypatch.setattr(
        retrieval_client.requests,
        "get",
        Mock(side_effect=requests.Timeout)
    )

    assert client.get("/health").status_code == 503


@pytest.mark.parametrize(
    "variable", ["OPENROUTER_API_KEY", "OPENROUTER_MODEL"]
)
def test_health_when_configuration_missing(
    client, monkeypatch, variable
):
    monkeypatch.delenv(variable)

    get = Mock()
    monkeypatch.setattr(retrieval_client.requests, "get", get)

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "LLM configuration missing"
    get.assert_not_called()
