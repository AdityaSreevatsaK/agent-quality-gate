# Would you ship it?

A candidate agent scores higher than the version it replaces, yet breaks
something that used to work. The strict gate blocks it. This example shows why a
release decision needs a case-by-case comparison and not only an overall score.

**This is a demonstration, not a benchmark.** The invoices are synthetic, both
agents are scripted Python, the bug is planted, and no model is involved.
Nothing here measures a real extractor or a live LLM.

It reuses the 20 cases and the strict gate from
[synthetic invoice extraction](../document_extraction/README.md) unchanged.

| Agent | Behaviour | Overall | Identifier cases |
| --- | --- | --- | --- |
| Baseline | Copies dates and supplier names exactly as printed | 18/20 | 2/2 |
| Candidate | Normalises both, and also normalises numeric invoice IDs | 19/20 | 1/2 |

The planted bug is one general rule, `str(int(invoice_id))`. It leaves
`9007199254740993` intact but turns `0007` into `7`, which is a different
invoice. The pass rate rises, so only the "newly failing" rule fires, and the
check exits with code 1.

Run from the repository root after the locked development install, using a new
baseline path:

```sh
uv run --locked aqg check examples/document_extraction/dataset.jsonl --config examples/document_extraction/aqg.toml --baseline runs-ship-baseline --agent examples.ship_decision.agent:build_baseline_agent --update-baseline --allow-failing-baseline
uv run --locked aqg check examples/document_extraction/dataset.jsonl --config examples/document_extraction/aqg.toml --baseline runs-ship-baseline --agent examples.ship_decision.agent:build_candidate_agent
```

The baseline has two known failures, so freezing it needs the explicit
`--allow-failing-baseline` acknowledgement.

## Export the result as JSON

```sh
uv run --locked python -m examples.ship_decision.export --output runs/ship-decision.json
```

The exporter runs both checks in a temporary folder. Pass/fail values, the
rules that fired and the exit code come from the toolkit's own logs and
comparison report. Logs redact answers, so each `output` comes from calling the
same agent again, and the export stops if that answer disagrees with the logged
verdict. It records the current commit, so it refuses to run while `src`,
`examples` or `pyproject.toml` have uncommitted changes.
