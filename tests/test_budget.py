from fastapi.testclient import TestClient

from app import main


def test_ask_returns_503_when_budget_is_spent(monkeypatch, fake_redis):
    async def spent():
        return 999.0

    async def fake_search(*args, **kwargs):
        raise AssertionError("не мали дійти до пошуку")

    monkeypatch.setattr(main, "spent_today", spent)
    monkeypatch.setattr(main, "search_chunks_hybrid", fake_search)

    client = TestClient(main.app)
    response = client.post("/ask", params={"question": "test question"})

    assert response.status_code == 503
    assert response.json()["detail"] == "Daily budget exceeded"


def test_cached_answer_is_served_when_budget_is_spent(monkeypatch, fake_redis):
    async def spent():
        return 999.0

    monkeypatch.setattr(main, "spent_today", spent)
    key = main.ask_cache_key("test question", None)
    fake_redis.store[key] = '{"answer": "з кешу", "sources": []}'

    client = TestClient(main.app)
    response = client.post("/ask", params={"question": "test question"})

    assert response.status_code == 200
    assert response.json()["answer"] == "з кешу"