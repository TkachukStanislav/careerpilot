from fastapi.testclient import TestClient

from app import main


def test_ask_returns_429_after_limit(monkeypatch, fake_redis):
    async def fake_search(*args, **kwargs):
        return []

    async def fake_answer(*args, **kwargs):
        return "У документах цього нема"

    monkeypatch.setattr(main, "search_chunks_hybrid", fake_search)
    monkeypatch.setattr(main, "answer_from_context", fake_answer)

    client = TestClient(main.app)
    codes = [
        client.post("/ask", params={"question": "test question"}).status_code
        for _ in range(11)
    ]

    assert codes[:10] == [200] * 10
    assert codes[10] == 429