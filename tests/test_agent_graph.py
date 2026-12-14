import asyncio
from types import SimpleNamespace

from google.genai import types

from app import agent_graph


def model_reply(part):
    """Схожий на відповідь Gemini об'єкт з однією частиною."""
    content = types.Content(role="model", parts=[part])
    return SimpleNamespace(candidates=[SimpleNamespace(content=content)])


def test_agent_calls_tool_and_returns_answer(monkeypatch):
    replies = [
        model_reply(types.Part(function_call=types.FunctionCall(name="find_vacancies", args={"query": "python"}))),
        model_reply(types.Part(text="Знайшов одну вакансію")),
    ]
    searches = []

    async def fake_model(contents, config):
        return replies.pop(0)

    async def fake_search(query):
        searches.append(query)
        return [{"id": 1, "title": "Python developer"}]

    monkeypatch.setattr(agent_graph, "ask_model", fake_model)
    monkeypatch.setitem(agent_graph.TOOLS, "find_vacancies", fake_search)

    answer = asyncio.run(agent_graph.run_graph_agent("Знайди вакансії"))

    assert answer == "Знайшов одну вакансію"
    assert searches == ["python"]


def test_agent_stops_when_model_keeps_asking_for_tools(monkeypatch):
    async def fake_model(contents, config):
        return model_reply(types.Part(function_call=types.FunctionCall(name="find_vacancies", args={"query": "python"})))

    async def fake_search(query):
        return []

    monkeypatch.setattr(agent_graph, "ask_model", fake_model)
    monkeypatch.setitem(agent_graph.TOOLS, "find_vacancies", fake_search)

    answer = asyncio.run(agent_graph.run_graph_agent("Знайди вакансії"))

    assert answer == "Агент не встиг завершити роботу за 5 кроків"
