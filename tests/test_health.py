from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


async def works():
    return True


async def broken():
    return False


def test_health_all_ok(monkeypatch):
    monkeypatch.setattr(main, "check_db", works)
    monkeypatch.setattr(main, "check_redis", works)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"db": "ok", "redis": "ok"}


def test_health_redis_down(monkeypatch):
    monkeypatch.setattr(main, "check_db", works)
    monkeypatch.setattr(main, "check_redis", broken)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"db": "ok", "redis": "error"}


def test_health_db_down(monkeypatch):
    monkeypatch.setattr(main, "check_db", broken)
    monkeypatch.setattr(main, "check_redis", works)

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"db": "error", "redis": "ok"}