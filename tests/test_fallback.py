import asyncio

import pytest
from google.genai import errors
from tenacity import wait_none

from app import llm
from app.config import settings


def make_client(models, fail_for):
    class FakeModels:
        async def generate_content(self, model, contents, config):
            models.append(model)
            if model in fail_for:
                raise errors.ServerError(503, {"error": {"message": "overloaded"}})
            return "OK"

    class FakeAio:
        pass

    class FakeClient:
        pass

    aio = FakeAio()
    aio.models = FakeModels()
    client = FakeClient()
    client.aio = aio
    return client


def test_falls_back_to_second_model(monkeypatch):
    models = []
    client = make_client(models, fail_for={settings.gemini_model})
    monkeypatch.setattr(llm, "client", client)
    monkeypatch.setattr(llm._call.retry, "wait", wait_none())

    result = asyncio.run(llm.generate("hi", None))

    assert result == "OK"
    assert models == [settings.gemini_model] * 3 + [settings.gemini_fallback_model]


def test_raises_when_both_models_fail(monkeypatch):
    models = []
    client = make_client(models, fail_for={settings.gemini_model, settings.gemini_fallback_model})
    monkeypatch.setattr(llm, "client", client)
    monkeypatch.setattr(llm._call.retry, "wait", wait_none())

    with pytest.raises(errors.ServerError):
        asyncio.run(llm.generate("hi", None))

    assert len(models) == 6