import asyncio
from types import SimpleNamespace

from google.genai import types

from app import llm


def tool_request(name):
    part = types.Part(function_call=types.FunctionCall(name=name, args={}))
    content = types.Content(role="model", parts=[part])
    return SimpleNamespace(
        function_calls=[SimpleNamespace(name=name, args={})],
        candidates=[SimpleNamespace(content=content)],
        text=None,
    )


def test_unknown_tool_does_not_crash_the_agent(monkeypatch):
    replies = [tool_request("delete_everything"), SimpleNamespace(function_calls=None, text="Готово")]

    async def fake_ask_model(contents, config):
        return replies.pop(0)

    monkeypatch.setattr(llm, "ask_model", fake_ask_model)

    answer = asyncio.run(llm.run_agent("Видали все"))

    assert answer == "Готово"