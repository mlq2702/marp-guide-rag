import pytest

from unittest.mock import Mock
from fastapi.testclient import TestClient

import main
import auth_storage
import auth_security


CREDENTIALS = {
    "email": "student@example.com",
    "password": "TestPassword123"
}


# use a separate temporary database for every test
@pytest.fixture(autouse=True)
def test_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        auth_storage, "DB_PATH", tmp_path / "test.db"
    )
    monkeypatch.setenv("AUTH_COOKIE_SECURE", "false")
    monkeypatch.setenv(
        "AUTH_ALLOWED_ORIGINS", "http://localhost:5173"
    )


@pytest.fixture
def client():
    with TestClient(main.app) as client:
        yield client


# register and log in a test user
def register_and_login(client, credentials):
    response = client.post(
        "/auth/register", json=credentials
    )
    assert response.status_code == 201

    response = client.post(
        "/auth/login", json=credentials
    )
    assert response.status_code == 200


def test_registration(client):
    response = client.post(
        "/auth/register", json=CREDENTIALS
    )

    assert response.status_code == 201
    assert response.json()["email"] == CREDENTIALS["email"]
    assert "password_hash" not in response.json()

    user = auth_storage.get_user_by_email(
        CREDENTIALS["email"]
    )

    assert user["password_hash"] != CREDENTIALS["password"]

    assert auth_security.verify_password(
        CREDENTIALS["password"], user["password_hash"]
    )


def test_duplicate_registration(client):
    client.post("/auth/register", json=CREDENTIALS)

    response = client.post("/auth/register", json={
        "email": "STUDENT@example.com",
        "password": CREDENTIALS["password"]
    })

    assert response.status_code == 409


@pytest.mark.parametrize("credentials", [
    {"email": "invalid-email", "password": "TestPassword123"},
    {"email": "student@example.com", "password": "short"}
])
def test_invalid_registration(client, credentials):
    response = client.post(
        "/auth/register", json=credentials
    )

    assert response.status_code == 400


def test_login(client):
    register_and_login(client, CREDENTIALS)

    assert "marp_session" in client.cookies

    response = client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == CREDENTIALS["email"]


def test_incorrect_password(client):
    client.post("/auth/register", json=CREDENTIALS)

    response = client.post("/auth/login", json={
        "email": CREDENTIALS["email"],
        "password": "WrongPassword"
    })

    assert response.status_code == 401
    assert "marp_session" not in client.cookies


def test_unknown_user(client):
    response = client.post("/auth/login", json=CREDENTIALS)

    assert response.status_code == 401


def test_cookie_security(client):
    client.post("/auth/register", json=CREDENTIALS)

    response = client.post("/auth/login", json=CREDENTIALS)

    cookie = response.headers["set-cookie"].lower()

    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "max-age=86400" in cookie

    token = client.cookies.get("marp_session")

    assert auth_storage.get_session_user(token) is None

    token_hash = auth_security.hash_session_token(token)

    assert auth_storage.get_session_user(token_hash) is not None


def test_secure_cookie(client, monkeypatch):
    monkeypatch.setenv("AUTH_COOKIE_SECURE", "true")

    client.post("/auth/register", json=CREDENTIALS)

    response = client.post("/auth/login", json=CREDENTIALS)

    assert "secure" in response.headers["set-cookie"].lower()


def test_expired_session(client):
    register_and_login(client, CREDENTIALS)

    with auth_storage.connect_db() as connection:
        connection.execute("UPDATE sessions SET expires_at = 0")

    assert client.get("/auth/me").status_code == 401


def test_invalid_session(client):
    client.cookies.set("marp_session", "invalid-token")

    assert client.get("/auth/me").status_code == 401


def test_logout(client):
    register_and_login(client, CREDENTIALS)

    token = client.cookies.get("marp_session")

    assert client.post("/auth/logout").status_code == 200
    assert client.get("/auth/me").status_code == 401

    client.cookies.set("marp_session", token)

    assert client.get("/auth/me").status_code == 401


def test_unauthenticated_access(client):
    assert client.get("/auth/me").status_code == 401

    assert client.post("/chat", json={
        "message": "Exam regulations"
    }).status_code == 401

    assert client.get("/conversations").status_code == 401


def test_untrusted_origin(client):
    register_and_login(client, CREDENTIALS)

    response = client.post(
        "/auth/logout",
        headers={"Origin": "https://untrusted.example.com"}
    )

    assert response.status_code == 403
    assert client.get("/auth/me").status_code == 200

    response = client.post(
        "/chat",
        json={"message": "Exam regulations"},
        headers={"Origin": "https://untrusted.example.com"}
    )

    assert response.status_code == 403


def test_conversation_history(client, monkeypatch):
    register_and_login(client, CREDENTIALS)

    monkeypatch.setattr(
        main, "retrieve_chunks", Mock(return_value=[])
    )

    response = client.post("/chat", json={
        "message": "Exam regulations"
    })

    assert response.status_code == 200

    conversation_id = response.json()["conversation_id"]

    response = client.post("/chat", json={
        "message": "Resit regulations",
        "conversation_id": conversation_id
    })

    assert response.status_code == 200
    assert response.json()["conversation_id"] == conversation_id

    response = client.get("/conversations")

    assert len(response.json()["conversations"]) == 1

    response = client.get(f"/conversations/{conversation_id}")

    assert response.status_code == 200
    assert len(response.json()["messages"]) == 2


def test_conversation_privacy(client, monkeypatch):
    register_and_login(client, CREDENTIALS)

    retrieve = Mock(return_value=[])

    monkeypatch.setattr(main, "retrieve_chunks", retrieve)

    response = client.post("/chat", json={
        "message": "Exam regulations"
    })

    assert response.status_code == 200

    conversation_id = response.json()["conversation_id"]

    with TestClient(main.app) as other_client:
        register_and_login(other_client, {
            "email": "another@example.com",
            "password": "TestPassword123"
        })

        response = other_client.get("/conversations")

        assert response.json()["conversations"] == []

        response = other_client.get(
            f"/conversations/{conversation_id}"
        )

        assert response.status_code == 404

        response = other_client.post("/chat", json={
            "message": "Another question",
            "conversation_id": conversation_id
        })

        assert response.status_code == 404

    retrieve.assert_called_once()
