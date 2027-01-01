# AQG project state and roadmap

**Status:** version 2.2.0 is a development candidate. Release is not approved. Recheck the source, tests and CI results before relying on this page; see [AGENTS.md](../AGENTS.md).

## Purpose

AQG makes behavioural regression testing reusable for existing agent applications, rather than being another agent framework. The goal is a reproducible local workflow: author meaningful cases, invoke a supplied agent, inspect answer and tool behaviour, freeze an approved baseline, detect regressions and report evidence. Faster onboarding and engineering productivity are hypotheses that need independent human measurement.

## How to verify the current state

- **Locally:** run the commands in [Testing](TESTING.md). They need no cloud account, API keys or paid model.
- **In CI:** `.github/workflows/ci.yml` runs seven jobs on pushes to `dev` and on PRs into `dev` or `master`: four OS/Python lanes, the offline examples, regression and installed-wheel checks, and a fresh onboarding run. Results are under [GitHub Actions](https://github.com/AdityaSreevatsaK/agent-quality-gate/actions). Pushes to `master` start no run.
- "Covered by offline tests" below means that the repository contains tests for the capability and that CI is configured to run them. It is not a statement about a particular run.

**Local result, 1 January 2027** (one Windows PC, Python 3.11.18):

| Check | Result |
| --- | --- |
| Quick unit suite | 2,853 passed, 14 skipped |
| LangGraph conformance, non-slow | 16 passed |
| Offline example scenarios | 8 of 8 passed |
| Regression gate, both integrations, privacy, console commands, installed wheel | passed |
| Slow suite | 85 passed |
| Full-lock public advisory scan | 126 of 126 versions checked, 0 known findings |

This does not cover Linux, Python 3.12, live providers or the AET integration check.

`master` can lag behind `dev`. Synchronising it requires a CI-verified `dev` commit and is [not a release approval](RELEASE_DECISION.md#branch-synchronisation-is-not-a-release). No hosted service, production deployment or package release is claimed.

## Capability map

| Area | State | Where to look, and limits |
| --- | --- | --- |
| Evaluation engine, adapters, deterministic checks, metrics, traces, reporting and judge | Implemented; covered by offline tests | src/agent_quality_gate, tests, [architecture](ARCHITECTURE.md). Trusted code; no guarantee for arbitrary live providers. |
| Baseline transaction, recovery, compare and statistical gates | Implemented; covered by offline tests | baseline.py, compare.py, stats.py; cooperative readers/writers only, not arbitrary filesystem crash recovery. |
| External-style apps and optional AET-generated app evaluation | Implemented; synthetic checks | integrations/, scripts/check_aet_apps.py; four AET templates (tool agent, Strands, LangGraph RAG, LlamaIndex RAG) at AET commit `f8951644`. AQG sees only the LlamaIndex app's HTTP answer, not its retrieval steps. No mandatory cross-repo runtime dependency or independent adoption. |
| Strict evaluation and baseline integrity | Implemented; covered by offline tests | Opt-in manifest, effective assertions, case/epoch coverage, judge uncertainty and a source fingerprint per custom scorer. The fingerprint does not cover modules the scorer imports or installed dependencies; see [usage](USAGE.md#strict-regression-gates). |
| Recorded input hashes | Implemented; covered by offline tests | dataset.py, run.py; the dataset is parsed and hashed from the same bytes, and a run exits 2 before any agent runs if a judge file changes during preparation. A judge file changed and then restored is not detected. Strict mode reads the dataset once more beforehand to check its cases, and exits 2 before any agent runs if the two reads differ. |
| Report rendering | Implemented; covered by offline tests | report.py, export.py; multi-line failure text stays in one table cell or bullet in Markdown, HTML and comparison reports. `aqg compare --output`, `aqg export` and the `comparison.md` of `aqg check` replace a report only once the new one is complete. `report.md` in a new run directory is written directly, so that a failed supervised run keeps its evaluation log. |
| Runtime and input safety | Implemented; covered by offline tests | Per-sample timeout, bounded dataset input (64 MiB default), safer errors and tracing cleanup; no guaranteed external side-effect cancellation. |
| LangGraph step limit | Implemented; covered by offline tests | adapters/langgraph.py; 100 steps per graph or subgraph run, recorded as an agent error. No override, and loops inside one step are not covered; see [usage](USAGE.md#step-limit-for-langgraph-agents). The Strands adapter has no such limit. |
| Live example limits | Implemented; checked with stubbed replies only, never against Bedrock | examples/bedrock.py; answer length, timeouts and one retry for the helpdesk, policy RAG and triage live agents. The live calculator example (Strands) sets no limits. |
| Run folder names | Implemented; covered by offline tests | run.py; runs that start at the same moment in one runs folder, including in separate processes, each get their own folder. The later name moves on to the next free microsecond, so it can be slightly ahead of the real start time. |
| Unseen LangGraph tool calls | Implemented; covered by offline tests | adapters/langgraph.py, scorers.py; calls that may have happened unseen are recorded as unknown, shown as `n/a`, and fail every tool check. A plain Python function called in a node is not detected if the graph also writes AI messages; see [usage](USAGE.md#tool-calls-the-langgraph-adapter-can-see). |
| Tool errors in tool-only cases | Implemented; covered by offline tests | scorers.py; a case that checks only tool use fails when an observed tool call returned an error. Old baselines are not recalculated; see [usage](USAGE.md#when-a-tool-returns-an-error). |
| Whole-run deadline | Implemented; covered by offline tests | worker.py; redacted runs only, parent owns baseline activation; Windows tree termination best effort. |
| Versioned TOML | Implemented; covered by offline tests | config.py; legacy four-field format retained, schema 1 evaluation/gate settings, explicit flags win. |
| Dataset preparation | Implemented; covered by offline tests | CSV/JSON/JSONL draft import, coverage counts, optional assertion requirement and exclusive write; no generation or approval of ground truth. |
| Document extraction | Implemented; covered by offline tests | [20 synthetic invoice cases](../examples/document_extraction/README.md), 4 targeted defects, strict regression and unchanged baseline. No OCR, PDF processing or live-model accuracy claims. |
| Exact value comparison and strict JSON | Implemented; covered by offline tests | scorers.py, dataset.py; exact plain numbers, booleans kept apart from numbers, repeated keys and non-finite numbers rejected in dataset lines and schema-checked answers. Applies to every run; see [usage](USAGE.md#how-values-are-compared). |
| Adapter evidence capture | Implemented; covered by offline tests | adapters/; every tool call and result in long Strands runs, Strands interrupts through `expect_interrupt`, LangGraph Functional API messages. Synthetic agents only. CI is configured to test only the locked Strands 1.64.0, not the declared minimum 1.59.0 or the versions between them. |
| Baseline renames and Inspect diagnostic files | Implemented; covered by offline tests | baseline.py retries for up to 1.5 seconds on Windows, then rolls back; run.py redacts Inspect's own files in default runs. Application log handlers, console output and older files are not covered; see [security](SECURITY.md). |
| Exit codes for incomplete evaluations | Implemented; covered by offline tests | cli.py, worker.py; `sys.exit()` and unhandled exceptions from evaluated code exit 2. |
| CI evidence retention | Configured in the workflow | [Actions housekeeping](ACTIONS_HOUSEKEEPING.md): 7 days for security evidence, 1 day for routine summaries. Record evidence needed for longer before it expires. |
| Ship-decision example | Implemented; covered by offline tests | [Scripted baseline and candidate](../examples/ship_decision/README.md) over the same 20 cases: higher overall score, blocked by the strict gate. Planted bug, no model involved. |
| Project licence | MIT | [LICENSE](../LICENSE), included in the wheel. Covers AQG only; review of third-party dependency licences is still outstanding. |
| Studio / graphical workflow | Planned, not implemented | Reuse shared config, draft validation, supervisor, evaluator and reports. |
| Enterprise deployment / approved independent use | Not approved | Independent engineers, authorised security/third-party licence/data reviewers, operational and release owner decisions required. |

## Design lessons

- Incomplete or vacuous cases, permissive dataset mismatch and skipped/disagreeing judges can make an exploratory run look healthy. Use strict gates, stable manifests and explicit failing-baseline acknowledgement; keep exploratory compatibility.
- A good reference alone is insufficient. Use deliberate defects, compare results and verify baseline preservation.
- Baseline replacement must stage/validate before mutation, retain prior versions and coordinate writers/readers. Do not auto-purge evidence or assert native reader continuity.
- Default content minimisation is not anonymisation. Treat IDs, paths, tool/model names and captured content as potentially sensitive. Trusted imports execute arbitrary code.
- Public advisories must cover every locked variant, not only the current OS runtime. The `meteorjson` fork used by the upstream SDKs has a maintenance horizon of 31 May 2027; re-evaluate before then. See [dependency review](DEPENDENCY_SECURITY_REVIEW.md).
- Evidence read after a run can be incomplete: Strands trims its own message history, so the adapter copies each message as it is added.
- A crash must not look like a gate result. Exit 0 and 1 are reserved for completed work; evaluated code that exits or fails outside AQG's handling returns 2.
- Never waive a failed gate. Distinguish green PR checks from post-merge checks and release authorisation.

## Remaining engineering work

1. **P0 ongoing:** keep evidence integrity intact. Known limits: scorer fingerprints do not cover modules a scorer imports, and only dataset and drafting inputs are size-capped (64 MiB); other local files, such as configuration, judge files and scorer source, are trusted inputs without a cap. Preserve old semantics through explicit versioned options. Verify any finding against current code before starting.
2. **P1:** independent two-framework pilot, actual developer timecards and defect detection evidence, documented release/security/third-party licence/data approvals, Windows ACL and retention procedure, and branch protection. No confidential or paid runs without approval. Continue monitoring SDK/fork advisories.
3. **P2:** richer dataset templates, review workflow, category/negative/boundary coverage and optional assisted draft generation. Never automatically approve generated expectations. Improve field-level extraction contracts and CLI diagnostics from real developer feedback.
4. **P3:** local-first Studio MVP: local browser UI, shared versioned settings, dataset review, supervised worker and report/compare views. No hosted service, database, multi-user auth or new paid dependency by default; validate architecture and security boundary before implementation. Trusted loopback UI is not a sandbox.
5. **P4:** broader adapters, approved provider integration, robust process/worker isolation and enterprise controls only when independently justified. No promotion until [release decision](RELEASE_DECISION.md) conditions are met.

## Operator and maintainer navigation

[Architecture](ARCHITECTURE.md) · [Runbook](STEP_BY_STEP.md) · [Usage](USAGE.md) · [Testing](TESTING.md) · [Recovery](OPERATIONAL_READINESS.md) · [Pilot](PILOT.md) · [Release](RELEASE_DECISION.md). Treat the latest code and live CI as authoritative; update this page after material changes.
