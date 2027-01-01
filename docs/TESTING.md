# Development and CI

Use Python 3.11.5+ or 3.12 and uv 0.10.0. The repository includes a reviewed `uv.lock`; resolve dependencies reproducibly via `uv lock --check` before syncing.

```sh
uv lock --check
uv sync --all-extras --group dev --locked
uv run --locked ruff check src examples
uv run --locked pyright
uv run --locked python scripts/run_checks.py
uv run --locked python scripts/run_checks.py --slow
uv run --locked python scripts/check_examples.py
uv run --locked python scripts/validate_independent_integrations.py --repeats 1
```

The default offline test runner selects **every unit-test module**, including the complete CLI module's non-slow cases. It prepares fresh synthetic calculator references for the CLI tests and cleans them up after verifying file integrity. All marked-slow unit tests, including CLI subprocess scenarios, token-price runs, expense, helpdesk, policy RAG, triage, supervised worker and document extraction end-to-end cases, plus the slow LangGraph conformance case, run via `uv run --locked python scripts/run_checks.py --slow`. The CI release-acceptance lane invokes this command and must report its selected/deselected test count. A new unit-test file must be registered in `scripts/run_checks.py` before CI can pass. Eight deterministic scenarios cover calculator (both adapters), orders, expense, policy RAG, helpdesk, triage and document extraction. The slow suite also checks strict baseline protection, worker timeout and four extraction defects. Dataset import and versioned settings are in the complete unit inventory.

When adding a new agent adapter or scorer, add focused unit tests, use synthetic evaluation data, and verify that default logs and traces do not leak prompts or tool arguments.

CI runs on Windows and Linux using Python 3.11 and 3.12. Keep live cloud-provider calls out of automated checks. The [resilience matrix](RESILIENCE.md) covers simultaneous writers, corrupt input, interrupted staged copies and non-destructive backup retention.

See [current state](CURRENT_STATE.md) for coverage limits and the [release checklist](RELEASE_CANDIDATE_CHECKLIST.md) for release criteria.

Additional release gates:

```sh
uv run --locked python scripts/verify_regression_gate.py
uv build --wheel
uv run --locked python scripts/check_distribution.py
```

The regression check freezes a passing Orders evaluation and verifies that a deliberately faulty refund-policy agent produces a non-zero regression exit while leaving the baseline untouched. The distribution check installs the built wheel into a disposable environment, then verifies CLI help, starter creation and escaped HTML output. Both are offline with respect to model providers.


## Merge and evidence rules

Require all seven jobs on the exact PR head (four OS/Python lanes, full offline examples, regression/installed-wheel acceptance, fresh onboarding). Compare the merged tree and verify the integrated run separately. Read actual job logs for failures; do not waive static, dependency, privacy or regression checks. Full-lock advisory scanning covers every registry version, including dev and unselected variants. Retained artefacts are review evidence, not security approval. See [current evidence](CURRENT_STATE.md) and [release checklist](RELEASE_CANDIDATE_CHECKLIST.md).


See [Actions housekeeping and retention](ACTIONS_HOUSEKEEPING.md) for the bounded CI evidence policy, cache settings and cleanup procedure. All seven jobs and their existing validation commands remain required; superseded PR runs may be cancelled, integrated dev runs remain distinct.
