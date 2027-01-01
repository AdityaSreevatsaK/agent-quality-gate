"""One-node LangGraph graph that sends each question to the generated app's own /ask route."""
import json

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langgraph.graph import END, START, MessagesState, StateGraph

from app.main import app


def ask(state):
    reply = TestClient(app).post("/ask", json={"question": state["messages"][-1].text})
    return {"messages": [AIMessage(json.dumps({"status": reply.status_code, **reply.json()}))]}


def build_graph():
    graph = StateGraph(MessagesState)
    graph.add_node("ask", ask)
    graph.add_edge(START, "ask")
    graph.add_edge("ask", END)
    return graph
