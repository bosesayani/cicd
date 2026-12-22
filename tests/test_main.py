from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_greeting():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello from the next release!"}


def test_health(monkeypatch):
    monkeypatch.setenv("APP_REVISION", "test-revision")
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "revision": "test-revision"}
