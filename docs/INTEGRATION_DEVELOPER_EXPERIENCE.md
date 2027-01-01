# AQG v2.2.0: developer experience and standalone integration audit

**Scope:** Two independently structured but self-authored synthetic projects; public `aqg` CLI used from each application directory. This is technical validation, not a usability study involving other engineers.

## Evidence

`uv run --locked python scripts/validate_independent_integrations.py --repeats 1` runs the following **from separate application directories**. The CI release job runs the same command, and it fails unless every result below holds:

| Integration | Independent app contract | Checked result |
| --- | --- | --- |
| Strands equipment warranty | Two tool calls, expired/valid assets, missing equipment and missing identifier | All 12 reference cases passed; one unchanged run passed; a faulty expiry policy caused CLI regression exit 1; baseline bytes unchanged |
| LangGraph supplier onboarding | Custom state, decision branching, explicit `input_map` and `output_map` | All 12 reference cases passed; one unchanged run passed; a faulty sanctions policy caused CLI regression exit 1; baseline bytes unchanged |

Neither integration imports AQG's implementation packages. Both use controlled local doubles, not remote model providers. The CI checks do not measure how long a new engineer would take to integrate a real application.

## Onboarding friction and mitigations

| Priority | Finding | Action and remaining limitation |
| --- | --- | --- |
| P1, experience | The direct CLI form repeats framework, agent, baseline and mapping parameters across three runs; a LangGraph custom-state invocation is especially long | Added one ready-to-run `aqg.toml` per standalone app; the good/broken comparison still uses documented `--agent` override |
| P1, documentation | `module:function` imports resolve relative to the process's working directory, not the location of a config file | Both guides specify activation from the root and execution from the application directory; the end-to-end script enforces this boundary |
| P2, correctness | A custom-state LangGraph requires both an input translator and an output translator, which can be overlooked | The example `aqg.toml` explicitly sets both. Broader preflight validation and diagnostics for absent maps are still candidates for a future improvement |
| P2, safety | An `aqg check --update-baseline` action creates files and backups, and default redaction retains some identifying metadata | All walkthroughs keep baselines under ignored `runs/`; explain backup retention and non-anonymous metadata before internal use |
| P2, proof | Project-authored demonstrations cannot demonstrate independent developer productivity or two-team adoption | Keep [the independent pilot evidence template](PILOT_EVIDENCE_TEMPLATE.md) blank until independent engineers take part |

## Local import-only preflight

The public `aqg doctor DATASET --config aqg.toml` command checks case schema, configuration selection and imported factory/mapping references from the application's current working directory **before** any agent evaluation. It does not construct or run the graph, call the model or create run directories. Because Python imports execute module-level code, operators must use trusted modules and should not assume zero file-system side effects.

A missing LangGraph input or output map is surfaced as an advisory because some valid graphs use the default messages channel; actual graph-state support is only known during execution. Run the dedicated synthetic integration checks to verify behaviour. See [onboarding](ONBOARDING.md).

## Reproducible start-to-finish pathway

1. Run `uv sync --all-extras --group dev --locked` at the AQG root, then activate the virtual environment.
2. Enter either `integrations/equipment_strands` or `integrations/vendor_langgraph`.
3. Run `aqg check dataset.jsonl --config aqg.toml --baseline runs/approved --runs-dir runs/evals --max-samples 1 --update-baseline`.
4. Run the same command without `--update-baseline`. Verify no regression and exit code 0.
5. Add `--agent agent:build_broken_agent` when checking again. Verify exit code 1, case-level explanations, and unchanged approved baseline.
6. For fully automated offline checks from the root, use `uv run --locked python scripts/validate_independent_integrations.py --repeats 2`.

**Important:** the script itself measures pass/fail and baseline integrity, not human elapsed onboarding time. No claims of time saved or team adoption are supported yet.

## Remaining engineering checks

- Run the integration acceptance matrix after future AQG packaging or adapter changes.
- Reference syntax and missing-module errors are checked with focused unit tests; missing LangGraph mapping hooks on custom-state graphs remain a separate preflight/diagnostic improvement candidate.
- Obtain an independent dependency and security review.
- Only a real team and an authorised security reviewer can supply actual rollout and confidential data approval evidence.

**Decision:** Appropriate for additional controlled synthetic engineering validation; not approved for customer production data, organisational roll-out or promotion of `master`.
