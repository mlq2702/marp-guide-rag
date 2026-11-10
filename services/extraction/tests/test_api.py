import pytest
from fastapi.testclient import TestClient   #lets tests call the API without starting a server
import config
from db import get_conn, init_db, save_version
from main import app

@pytest.fixture
def client(tmp_path, monkeypatch):
    # each test gets its own temporary database file, so real data is never touched
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    conn = get_conn()
    init_db(conn)
    save_version(conn, "marp-001", "abc123", "Academic Regulations",
                 "https://example.com/regulations.pdf", [(1, "page one"), (2, "page two")])
    conn.close()
    return TestClient(app)

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_get_pages_returns_contract_shape(client):
    response = client.get("/documents/marp-001/contents/abc123/pages")
    assert response.status_code == 200
    body = response.json()
    assert body["document_id"] == "marp-001"
    assert body["content_hash"] == "abc123"
    assert body["title"] == "Academic Regulations"
    assert body["pages"][0] == {"page_number": 1, "text": "page one"}

def test_unknown_document_returns_404(client):
    assert client.get("/documents/nope/contents/abc123/pages").status_code == 404

def test_unknown_hash_returns_404(client):
    assert client.get("/documents/marp-001/contents/wronghash/pages").status_code == 404