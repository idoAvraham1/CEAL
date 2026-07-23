import os

# Offline, deterministic retrieval for tests (no model downloads).
os.environ.setdefault("RAG_EMBEDDER", "hashing")
os.environ.setdefault("RAG_STORE", "memory")

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_healthz():
    r = client.get("/healthz")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["service"] == "rag"
    assert body["docs"] >= 40  # corpus is ~45 docs
