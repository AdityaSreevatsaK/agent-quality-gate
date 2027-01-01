# Architecture

AQG is a local-first Python CLI and library that evaluates independently supplied agents; it does not create their application or select their providers. See [current state](CURRENT_STATE.md) for verification and roadmap.

## Execution and data flow

```text
CLI / future local UI
  -> config.py + dataset.py / dataset_prep.py (validate, draft review)
  -> optional worker.py (fresh supervised process for run/check)
  -> run.py (Inspect AI task, per-case limit, memory log)
  -> adapters/strands.py or adapters/langgraph.py
  -> scorers.py + tool_metrics.py + optional judge.py
  -> redacted Inspect log, local OpenTelemetry summary, report.md
  -> parent compare.py + stats.py / readings.py
  -> baseline.py (validated activation only on explicit request)
  -> report.py / export.py (Markdown, HTML, optional local PDF)
```

## Stack and boundaries

- Python >=3.11.5; uv locked installation, uv_build packaging; CLI entry `agent_quality_gate.cli:main`.
- Inspect AI drives evaluation; Pydantic and JSON Schema validate cases; OpenTelemetry SDK and optional OpenInference instrumentation record traces; fsspec and compatible agent-client-protocol support dependencies. Optional Strands, LangGraph/LangChain and Bedrock LangGraph extras are separate from core. Versions and hashes: pyproject.toml and uv.lock.
- Agent factory and mappings are trusted Python references. Strands and LangGraph adapters normalise answers, tool calls, errors and available usage, and record runs that stop at an interrupt; LangGraph also supports mapped state. Framework/provider setup belongs to the application.
- Legacy TOML and schema 1 settings resolve before execution. CLI flags override configured values; baseline activation and content capture are explicit CLI actions. Dataset preparation imports existing draft cases without invoking factories or providers.
- Strict manifests record dataset fingerprint, case/epoch identities, evaluation settings and a source fingerprint per custom scorer (its own files only, not what they import); comparison refuses mismatched or incomplete evidence. Non-strict exploration is retained. Optional judge modes have uncertainty and provider-dependent limitations.
- Whole-run supervision keeps comparison and baseline activation in the parent. Process-tree termination is best effort, not isolation. Baseline staging, exclusive cooperative locks, prior snapshots and reader handover protect cooperating callers; direct filesystem readers and abrupt power loss are outside the guarantee.
- Default logs/traces minimise payloads rather than guarantee anonymisation. Explicit capture and even identifiers require approved data handling. No cloud datastore, hosted UI, remote execution service or automatic release deployment.
- AET scaffolds independently runnable apps; AQG can evaluate generated targets via scripts/check_aet_apps.py. No mandatory runtime dependency in either direction.

For detailed module and CLI contracts see [maintainer reference](MAINTAINER_GUIDE.md), [usage](USAGE.md) and [resilience](RESILIENCE.md). For adoption evidence see [pilot](PILOT.md), [leadership showcase](LEADERSHIP_SHOWCASE.md) and [value assessment](VALUE_ASSESSMENT.md).
