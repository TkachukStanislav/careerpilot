import pytest

from app import cache, main


class FakeRedis:
    def __init__(self):
        self.store = {}

    async def get(self, key):
        return self.store.get(key)

    async def set(self, key, value, ex=None):
        self.store[key] = value

    async def incr(self, key):
        self.store[key] = int(self.store.get(key, 0)) + 1
        return self.store[key]

    async def expire(self, key, seconds):
        return True


@pytest.fixture
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(main, "redis_client", fake)
    monkeypatch.setattr(cache, "redis_client", fake)
    return fake

@pytest.fixture(autouse=True)
def no_budget_db(monkeypatch):
    async def zero():
        return 0.0

    monkeypatch.setattr(main, "spent_today", zero)
