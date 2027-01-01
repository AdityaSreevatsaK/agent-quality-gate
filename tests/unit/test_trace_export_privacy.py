"""Test default OpenTelemetry payload redaction and explicit opt-in capture."""
from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.trace import Status, StatusCode

from agent_quality_gate.trace_summary import summarise_traces
from agent_quality_gate.tracing import JsonlSpanExporter

SENTINEL = "AQG-SYNTHETIC-SECRET-DO-NOT-PERSIST-f91c4"


def write_fixture(path: Path, redact: bool) -> None:
    provider = TracerProvider()
    provider.add_span_processor(
        SimpleSpanProcessor(JsonlSpanExporter(path, redact_errors=redact))
    )
    tracer = provider.get_tracer("aqg-privacy-regression")
    with tracer.start_as_current_span("eval_case") as root:
        root.set_attribute("eval.sample_id", "synthetic-case-1")
        root.set_attribute("eval.epoch", 1)
        root.set_attribute("custom.request_input", SENTINEL)
        root.set_attribute("gen_ai.input.messages", SENTINEL)
        root.add_event(
            "custom event with " + SENTINEL,
            {"custom.tool_result": SENTINEL},
        )
        with tracer.start_as_current_span("synthetic-model"):
            from opentelemetry import trace
            trace.get_current_span().set_attribute("gen_ai.operation.name", "chat")
            trace.get_current_span().set_attribute("llm.prompt", SENTINEL)
        with tracer.start_as_current_span("synthetic-tool") as child:
            child.set_attribute("gen_ai.operation.name", "execute_tool")
            child.set_attribute("gen_ai.tool.name", "search")
            child.set_attribute("custom.parameters", SENTINEL)
            child.record_exception(ValueError(SENTINEL))
            child.set_status(Status(StatusCode.ERROR, SENTINEL))
    provider.shutdown()


def test_default_traces_do_not_store_arbitrary_span_attributes_or_events(tmp_path: Path) -> None:
    path = tmp_path / "default.jsonl"
    write_fixture(path, redact=True)
    raw = path.read_text(encoding="utf-8")
    assert SENTINEL not in raw
    spans = [json.loads(x) for x in raw.splitlines()]
    assert len(spans) == 3
    root = next(s for s in spans if s["name"] == "eval_case")
    assert root["attributes"] == {"eval.sample_id": "synthetic-case-1", "eval.epoch": 1}
    custom_event = root["events"][0]
    assert custom_event["name"] == "[REDACTED]"
    assert custom_event["attributes"] == {}
    assert not root.get("resource")
    assert not root.get("instrumentation_scope")
    assert all(s["name"] in {"eval_case", "[REDACTED]"} for s in spans)
    tool = next(s for s in spans if s["attributes"].get("gen_ai.tool.name") == "search")
    exception = next(event for event in tool["events"] if event["name"] == "exception")
    assert exception["attributes"]["exception.type"] == "ValueError"
    assert exception["attributes"]["exception.message"] == "[REDACTED]"
    assert tool["status"]["description"] == "[REDACTED]"


def test_default_traces_still_support_model_tool_duration_summary(tmp_path: Path) -> None:
    path = tmp_path / "default.jsonl"
    write_fixture(path, redact=True)
    [summary] = summarise_traces(path)
    assert summary.sample_id == "synthetic-case-1"
    assert summary.epoch == 1
    assert summary.model_calls == 1
    assert summary.tool_calls == ["search"]
    assert summary.tool_errors == 1


def test_explicit_capture_still_retains_attributes_and_custom_events(tmp_path: Path) -> None:
    path = tmp_path / "capture.jsonl"
    write_fixture(path, redact=False)
    raw = path.read_text(encoding="utf-8")
    assert SENTINEL in raw
    spans = [json.loads(x) for x in raw.splitlines()]
    assert any("custom.request_input" in s.get("attributes", {}) for s in spans)
    assert any(s["name"] == "synthetic-tool" for s in spans)
    assert any(
        SENTINEL in event.get("name", "")
        for span in spans
        for event in span.get("events", [])
    )


# A child process, because Inspect opens its log files once per process, on the first evaluation.
LOGGING_EVALUATIONS = """
import logging
import sys
from pathlib import Path

from inspect_ai import Task
from inspect_ai.dataset import Sample
from inspect_ai.solver import solver

from agent_quality_gate.run import run_task

root = Path(sys.argv[1])
logging.getLogger().addHandler(logging.FileHandler(root / "application.log", encoding="utf-8"))
log = logging.getLogger("synthetic.framework")

@solver
def noisy(payload):
    async def solve(state, generate):
        log.warning("malformed tool arguments: %s", payload, extra={"tool_input": payload})
        try:
            raise ValueError(payload)
        except ValueError:
            log.exception("failed on prompt %s", payload)
        raise RuntimeError(payload)
    return solve

for name, capture in (("first", False), ("second", False), ("captured", True)):
    run_dir = root / name
    run_dir.mkdir()
    task = Task(dataset=[Sample(id="case", input="synthetic")], solver=noisy(f"SYNTHETIC-{name}-PAYLOAD"))
    run_task(task, run_dir, capture_content=capture)
"""


@pytest.mark.slow
def test_redacted_evaluations_keep_logged_payloads_out_of_inspect_log_files(tmp_path: Path) -> None:
    env = os.environ | {
        "INSPECT_TRACE_FILE": str(tmp_path / "trace.log"),
        "INSPECT_PY_LOGGER_FILE": str(tmp_path / "py-logger.log"),
    }
    child = subprocess.run(
        [sys.executable, "-c", LOGGING_EVALUATIONS, str(tmp_path)],
        cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120, check=False,
    )
    assert child.returncode == 0, child.stderr

    trace = gzip.decompress((tmp_path / "trace.log.gz").read_bytes()).decode("utf-8")
    for written in (trace, (tmp_path / "py-logger.log").read_text(encoding="utf-8")):
        assert "SYNTHETIC-first-PAYLOAD" not in written
        assert "SYNTHETIC-second-PAYLOAD" not in written
        # Capture mode comes last, so this also proves that the redaction was undone.
        assert "SYNTHETIC-captured-PAYLOAD" in written
    records = [json.loads(line) for line in trace.splitlines()]
    assert [r["level"] for r in records if r.get("logger") == "synthetic.framework"] == ["WARNING", "ERROR"] * 2
    assert "ValueError" in {r.get("exception") for r in records}
    application = (tmp_path / "application.log").read_text(encoding="utf-8")
    assert "SYNTHETIC-first-PAYLOAD" in application and "SYNTHETIC-second-PAYLOAD" in application
