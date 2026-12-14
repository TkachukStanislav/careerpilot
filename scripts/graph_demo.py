from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):                  # блокнот: що в ньому лежить
    count: int


def add_one(state: State):               # вузол: звичайна функція
    print("крок", state["count"])
    return {"count": state["count"] + 2}  # що змінити в блокноті


def decide(state: State):                # куди йти далі
    return "add_one" if state["count"] < 5 else END


graph = StateGraph(State)
graph.add_node("add_one", add_one)                # додали станцію
graph.add_edge(START, "add_one")                  # стрілка зі старту
graph.add_conditional_edges("add_one", decide)    # стрілка з умовою
app = graph.compile()

print(app.invoke({"count": 0}))                   # запуск із порожнім лічильником