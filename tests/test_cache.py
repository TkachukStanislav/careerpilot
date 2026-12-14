from fastapi.testclient import TestClient

from app import main


def test_ask_uses_cache(monkeypatch, fake_redis):
    calls = {"n": 0}

    async def fake_search(*args, **kwargs):
        return []

    async def fake_answer(*args, **kwargs):
        calls["n"] += 1
        return "У документах цього нема"

    monkeypatch.setattr(main, "search_chunks_hybrid", fake_search)
    monkeypatch.setattr(main, "answer_from_context", fake_answer)

    client = TestClient(main.app)
    first = client.post("/ask", params={"question": "test question"})
    second = client.post("/ask", params={"question": "test question"})

    assert first.json() == second.json()
    assert calls["n"] == 1
    assert len([k for k in fake_redis.store if k.startswith("ask:")]) == 1
