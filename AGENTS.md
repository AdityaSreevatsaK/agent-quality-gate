# AQG agent operating guide

AQG is the Agent Quality Gate, a local-first evaluation library and CLI for **existing** Strands and LangGraph applications. Distribution: `agent-quality-gate`; import: `agent_quality_gate`; command: `aqg`. The version declared in pyproject.toml is not a release approval.

## Non-negotiable boundaries

- Work on `dev` via isolated topic branches and reviewed PRs. The default `master` may lag behind `dev`. Change it only with the repository owner's explicit approval, either to synchronise it from a CI-verified `dev` commit or for an authorised release decision. A synchronisation is not a release approval. Never promote, tag, publish or rewrite it on the strength of a green CI run.
- Routine non-sensitive changes within the assigned scope need no repeated approval. Preserve owner-specific release, access, cost and security restrictions. No force pushes, unapproved destructive cleanup, paid provider calls, external publication or confidential data.
- This is a public repository: branches, commits, PRs, logs, artefacts and metadata are publication surfaces. Inspect the exact outgoing changes, relevant provenance and CI exposure before writing. Do not include personal or confidential information, secrets or unapproved operational evidence. Escalate material risk before acting; never invent evidence.
- AQG executes trusted local Python, including import-time code in doctor. It is not a sandbox or a production deployment service. Synthetic CI, authored pilots and subprocess timings are not independent adoption, productivity or security approval.

## Mandatory discovery before substantial work

1. If a working tree exists, inspect `git status --short --branch`, HEAD, remotes, branch tracking, recent commits and diffs. Otherwise inspect current remote refs and state explicitly that local status is unavailable. Do not discard another contributor's changes.
2. Inspect open PRs/issues, changed files, relevant recent merged PRs and workflow definitions. Establish base SHA, overlap, exact tested head, checks, branch protection and permissions. If an API is inaccessible, record unknown; never assume green.
3. Read the actual entry points, affected modules, tests, `pyproject.toml`, `uv.lock` and documentation. Determine current runtime and optional integration availability. Check release/package/deployment state; AQG currently has no hosted application or authorised package publication workflow. Recheck rather than assume this remains true.
4. Distinguish **planned**, **partial/source-only**, **implemented**, **CI-verified synthetic**, **merged**, **live/independently verified**, **deprecated** and **release-authorised**. Record exact commit, PR, test/run and outstanding evidence. A stale document, old run or AI handover cannot establish current status.
5. Choose a disjoint scope and branch; declare acceptance tests and dependencies. Reconcile changes to the base before publishing or merging. Never bypass checks.

## Canonical reading map

| Need | Source |
| --- | --- |
| Current state, evolution, milestones, risks and roadmap | [CURRENT_STATE.md](docs/CURRENT_STATE.md), [CHANGELOG.md](CHANGELOG.md) |
| Installation, CLI and examples | [STEP_BY_STEP.md](docs/STEP_BY_STEP.md), [ONBOARDING.md](docs/ONBOARDING.md), [USAGE.md](docs/USAGE.md) |
| Architecture and implementation details | [ARCHITECTURE.md](docs/ARCHITECTURE.md), [MAINTAINER_GUIDE.md](docs/MAINTAINER_GUIDE.md), source |
| CI and acceptance | [TESTING.md](docs/TESTING.md), [.github/workflows/ci.yml](.github/workflows/ci.yml), tests |
| Security, recovery and dependency evidence | [SECURITY.md](docs/SECURITY.md), [RESILIENCE.md](docs/RESILIENCE.md), [OPERATIONAL_READINESS.md](docs/OPERATIONAL_READINESS.md), [DEPENDENCY_SECURITY_REVIEW.md](docs/DEPENDENCY_SECURITY_REVIEW.md) |
| Release and independent pilots | [RELEASE_DECISION.md](docs/RELEASE_DECISION.md), [RELEASE_CANDIDATE_CHECKLIST.md](docs/RELEASE_CANDIDATE_CHECKLIST.md), [SECURITY_APPROVAL_HANDOFF.md](docs/SECURITY_APPROVAL_HANDOFF.md), [PILOT.md](docs/PILOT.md) |

## Engineering contracts

- Reuse the same validated case schema, config loader, scoring and comparison logic across CLI and future UI. Legacy flat TOML and non-strict exploration remain supported; strict gates reject incomplete/mismatched evidence and vacuous cases. Do not silently reinterpret old baselines or make raw capture configurable.
- Agent factories and mappings are application-owned. No mandatory runtime dependency on AET: generated AET apps are optional external evaluation targets. Do not copy application secrets or provider credentials.
- Preserve default redaction, aggregate-only draft review, validated paths, bounded input, transactional baseline staging, locks, retained backups and cooperative reader handover. Preserve the original baseline on failures. Whole-run supervision is opt-in, parent-owned baseline activation, best-effort worker-tree termination; detached processes and arbitrary side effects are outside the guarantee.
- New deterministic assertions need meaningful positive and negative witnesses. Keep case IDs and expected contracts stable, preserve exact structured identifiers, and test targeted mutations independently of the implementation. Imported dataset answers are drafts, never automatically approved ground truth.
- Do not treat LLM judge uncertainty, omitted cases, provider failures, insufficient repeated epochs or old snapshots as quality improvements. Redaction does not guarantee anonymisation.
- Keep CLI exit-code contracts: execution/validation error 2; comparison regression 1; successful operation 0 (an exploratory run may contain failing cases). Use strict check for release-quality regression decisions.

## Development and verification

Use Python 3.11.5+ (CI verifies 3.11 and 3.12), uv 0.10.0 and the reviewed lock. From repo root:

```sh
uv lock --check
uv sync --all-extras --group dev --locked
uv run --locked ruff check src examples
uv run --locked pyright
uv run --locked python scripts/run_checks.py
uv run --locked python scripts/run_checks.py --slow
uv run --locked python scripts/check_examples.py
```

Register every new unit-test module in scripts/run_checks.py. Retain full adapter conformance, offline examples, strict regression, privacy, dependency inventory and all-lock advisory coverage, installed-wheel and fresh onboarding checks. See TESTING.md for specialised scripts. Use exact workflow commands rather than silently reducing coverage. Run focused checks locally if available, then require all seven CI jobs on the exact PR head before merging into dev. Recheck the base and merged tree; record integrated run status separately. If lint fails, inspect all modified lines (120-character limit), then rerun actual static checks; if advisory checks fail, verify exact lock coverage and fix the dependency rather than waive the gate.

Keep ordinary CI credential-free, offline for model execution and strictly zero-cost. Review [Actions housekeeping](docs/ACTIONS_HOUSEKEEPING.md) at task start and closure: inventory runs, artefacts, caches, workflow definitions and actual retention; use 1 day for routine summaries, 7 days for diagnostic/security evidence, longer only with an explicit evidence need. Cancel superseded PR runs, retain every required validation and integrated run, avoid redundant uploads and persistent caches. Delete only verified obsolete resources within authorised scope after checking references, active runs and recovery/audit requirements; record exact deleted IDs and bytes from before/after inventories. Never bypass unavailable access or claim deletion from expiry estimates. No paid capacity, automatic paid infrastructure or deployment.

## Standing documentation responsibility

For each material change, update the relevant canonical usage/architecture/testing/security document, CURRENT_STATE.md and CHANGELOG.md as appropriate in the same PR. Keep mutable evidence in CURRENT_STATE.md, versioned decision records in release/security documents and procedural detail in the maintainer guide. Do not duplicate status snapshots across every file. Label earlier evidence by exact revision; never claim a pending result passed.

At handover record: base/head, changed scope, PR and CI URLs, exact observed results, limitations, remaining priorities and owner decisions. If checks or a local runtime are unavailable, report the gap. Never rely on previous conversations to recover essential instructions.
