from typing import TypedDict

from google.genai import types
from langgraph.errors import GraphRecursionError
from langgraph.graph import StateGraph, START, END

from app.llm import ask_model, TOOLS, SYSTEM_PROMPT    # твій готовий код

CONFIG = types.GenerateContentConfig(
    system_instruction=SYSTEM_PROMPT,
    tools=list(TOOLS.values()),
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)


class State(TypedDict):
    contents: list                  # блокнот: уся розмова


async def call_model(state: State):
    response = await ask_model(state["contents"], CONFIG)
    answer = response.candidates[0].content
    return {"contents": state["contents"] + [answer]}   # стара розмова + відповідь


async def call_tools(state: State):
    parts = []
    for part in state["contents"][-1].parts:          # що попросила модель
        if part.function_call:
            call = part.function_call
            tool = TOOLS.get(call.name)
            result = await tool(**call.args) if tool else {"error": "Такого інструмента нема"}
            parts.append(types.Part.from_function_response(name=call.name, response={"result": result}))
    return {"contents": state["contents"] + [types.Content(role="user", parts=parts)]}


def decide(state: State):
    if any(part.function_call for part in state["contents"][-1].parts):
        return "tools"      # модель просить інструмент
    return END              # модель уже відповіла


graph = StateGraph(State)
graph.add_node("model", call_model)
graph.add_node("tools", call_tools)
graph.add_edge(START, "model")
graph.add_conditional_edges("model", decide)
graph.add_edge("tools", "model")                      # стрілка назад
app = graph.compile()


async def run_graph_agent(question: str) -> str:
    start = types.Content(role="user", parts=[types.Part(text=question)])
    try:
        result = await app.ainvoke({"contents": [start]}, {"recursion_limit": 10})   # як range(5)
    except GraphRecursionError:
        return "Агент не встиг завершити роботу за 5 кроків"
    return "".join(part.text or "" for part in result["contents"][-1].parts)
