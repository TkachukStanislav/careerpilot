from fastapi.testclient import TestClient

from app import main
from app.models import Chunk

client = TestClient(main.app)


async def fake_search(question, limit=3, document_id=None):
    chunk = Chunk(document_id=8, position=0, text="Знає Redis")
    return [(chunk, 0.3)]


async def fake_answer(question, fragments):
    return "Так, знає Redis [1, 2]."


def test_ask_returns_only_existing_sources(monkeypatch, fake_redis):
    monkeypatch.setattr(main, "search_chunks_hybrid", fake_search)
    monkeypatch.setattr(main, "answer_from_context", fake_answer)

    response = client.post("/ask", params={"question": "Чи знає він Redis?"})

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "Так, знає Redis [1, 2]."
    assert [source["number"] for source in body["sources"]] == [1]