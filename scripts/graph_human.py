from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command


class State(TypedDict):
    letter: str
    status: str


def write_letter(state: State):
    return {"letter": "Доброго дня! Хочу у вашу команду."}


def ask_human(state: State):
    decision = interrupt(state["letter"])          # ПАУЗА
    return {"status": decision}


graph = StateGraph(State)
graph.add_node("write", write_letter)
graph.add_node("human", ask_human)
graph.add_edge(START, "write")
graph.add_edge("write", "human")
graph.add_edge("human", END)
app = graph.compile(checkpointer=InMemorySaver())  # пам'ять для паузи

config = {"configurable": {"thread_id": "1"}}      # номер розмови

first = app.invoke({"letter": "", "status": ""}, config)
print("Лист:", first["__interrupt__"][0].value)

answer = input("Схвалити? (yes/no): ")
result = app.invoke(Command(resume=answer), config)  # продовжити
print("Статус:", result["status"])