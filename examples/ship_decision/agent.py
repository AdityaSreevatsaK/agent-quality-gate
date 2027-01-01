"""Two scripted versions of the synthetic invoice extractor; no model, network or credentials."""

import json
from collections.abc import Callable
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph

from examples.document_extraction.agent import extract


def _printed_field(text: str, name: str) -> str | None:
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip().casefold() == name:
            return value.strip() or None
    return None


def extract_baseline(text: str) -> dict[str, Any]:
    """Current version: copies the date and supplier exactly as printed on the invoice."""
    return {
        **extract(text),
        "supplier": _printed_field(text, "supplier"),
        "date": _printed_field(text, "date"),
    }


def _normalise_invoice_id(invoice_id: str | None) -> str | None:
    # Planted bug: a tidy-looking general rule, but identifiers are not numbers and lose leading zeros.
    return str(int(invoice_id)) if invoice_id and invoice_id.isdecimal() else invoice_id


def extract_candidate(text: str) -> dict[str, Any]:
    """Proposed version: normalises dates and supplier names, and also numeric invoice IDs."""
    result = extract(text)
    return {**result, "invoice_id": _normalise_invoice_id(result["invoice_id"])}


def _build(extractor: Callable[[str], dict[str, Any]]) -> CompiledStateGraph:
    def node(state: MessagesState) -> dict[str, list[BaseMessage]]:
        result = extractor(state["messages"][-1].text)
        return {"messages": [AIMessage(content=json.dumps(result, allow_nan=False))]}

    graph = StateGraph(MessagesState)
    graph.add_node("extract", node)
    graph.add_edge(START, "extract")
    graph.add_edge("extract", END)
    return graph.compile()


def build_baseline_agent() -> CompiledStateGraph:
    return _build(extract_baseline)


def build_candidate_agent() -> CompiledStateGraph:
    return _build(extract_candidate)
