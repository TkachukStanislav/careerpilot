from fastapi.testclient import TestClient
from google.genai import errors

from app import main


def test_ask_returns_503_when_gemini_fails(monkeypatch, fake_redis):
    async def fake_search(*args, **kwargs):
        return []

    async def boom(*args, **kwargs):
        raise errors.ServerError(503, {"error": {"message": "overloaded"}})

    monkeypatch.setattr(main, "search_chunks_hybrid", fake_search)
    monkeypatch.setattr(main, "answer_from_context", boom)

    client = TestClient(main.app, raise_server_exceptions=False)
    response = client.post("/ask", params={"question": "test question"})

    assert response.status_code == 503