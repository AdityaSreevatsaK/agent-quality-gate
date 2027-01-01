# AQG 2.2.0: technical release-candidate checklist

**Version declared:** `2.2.0` in `pyproject.toml`.  
**Release state:** **Technical preparation only.** No release from `master`, release tag, package publication, confidential-data approval or independent team adoption is authorised by this checklist. The repository owner may separately approve synchronising `master` from a CI-verified `dev` commit; that is not a release approval. Full decision: [RELEASE_DECISION.md](RELEASE_DECISION.md).

Run every check again on the exact candidate commit. A result for one commit says nothing about another.

## Technical gates

| Gate | Reproducible command | What a pass means |
| --- | --- | --- |
| Four OS/Python combinations | The four CI lanes: Windows and Ubuntu, Python 3.11/3.12, `uv lock --check`, static checks, complete non-slow unit inventory and local smoke | All four lanes green on the candidate commit |
| Non-slow unit tests | `uv run --locked python scripts/run_checks.py` | No failures; record the count, which depends on the commit |
| Non-slow LangGraph conformance | `uv run --locked python -m pytest -q -m "not slow" tests/conformance` | No failures; the one marked-slow case is checked separately |
| CLI subprocess integration and slow conformance | `uv run --locked python scripts/run_checks.py --slow` | Every marked-slow case across all unit modules and conformance ran and passed |
| Synthetic runtime and fault-detection evidence | `uv run --locked python -m scripts.benchmark_agent_evaluations --repeats 2 --output-dir NEW_DIR` | Actual per-run CLI time and controlled defect detection; **not** developer productivity or real model-provider throughput |
| Two standalone agent integrations | `uv run --locked python scripts/validate_independent_integrations.py --repeats 1` | Strands equipment and LangGraph supplier apps: 12 synthetic reference cases each, good/bad regression tests pass |
| Synthetic redaction checks | `uv run --locked python scripts/check_privacy_e2e.py` | Both adapters checked; does not establish anonymisation of all metadata |
| Reproducible synthetic project rehearsal | `uv run --locked python scripts/pilot_rehearsal.py --output-dir NEW_DIR --repeats 1` | Redacted baseline, unchanged comparison, deliberate regression and baseline integrity |
| Fresh isolated wheel install | `uv build --wheel`, then `uv run --locked python scripts/check_distribution.py` | Wheel installs in a disposable environment; import, metadata, templates, CLI commands, escaped HTML and read-only backup discovery work |
| Adversarial baseline/CLI safety | `uv run --locked python scripts/run_checks.py` | Concurrent publishers, corrupt logs, partial copy interruption and backup retention preserve operator data; see [resilience matrix](RESILIENCE.md) |
| Runtime public advisory scan | `uv run --locked python scripts/audit_public_advisories.py --output-dir NEW_DIR` | Observational; covers the exported runtime selection only |
| Full-lock public advisory scan | `uv run --locked python scripts/audit_all_locked_variants.py --output-dir NEW_DIR --fail-on-findings` | Every locked registry version, including dev packages and OS/Python alternatives, was queried and has no known public advisory |
| Packaging and branch integrity | Current `dev` CI, and `master` changed only by owner-approved synchronisation from a CI-verified `dev` commit | Recheck after the final merge |

All automated case inputs in these gates are synthetic. Neither a passing gate nor a signed report indicates customer production security approval. No billable model-provider calls are permitted in CI.

The [security approval handover](SECURITY_APPROVAL_HANDOFF.md) records the package coverage gaps of runtime-only scans and the two licence-file exceptions for human review. It does not authorise confidential data handling or changes to `master`.

## Failure policy and evidence interpretation

- **Do not merge if any of the seven CI jobs fails, is cancelled, is skipped unexpectedly or has not completed.**
- The test runner generates disposable synthetic logs, including two intentionally introduced score failures; it refuses to overwrite existing files and checks their digests before cleanup. A green generated fixture validates the current CLI contract only.
- `aqg run` can return exit 0 for a completed evaluation with failing cases; `aqg check` and `aqg compare` enforce the configured regression thresholds. Keep tests for both behaviours.
- Slow testing must cover **all** marked-slow unit cases, including token price CLI checks and expense, helpdesk, policy RAG and triage end-to-end checks, plus the LangGraph CLI conformance case. Check the pytest selected/deselected summary in the release job.

## Onboarding and operational readiness

- Run `aqg doctor` on both synthetic integrations from their application directories before first evaluation.
- Confirm the installed **base wheel** supports `aqg doctor` without installing a framework extra; verify it does not create evaluation runs and that missing modules return exit 2.
- Verify LangGraph mapper advisory text, config/CLI precedence and invalid JSONL diagnostics.
- Review the [onboarding](ONBOARDING.md), [operational recovery](OPERATIONAL_READINESS.md) and [adoption evidence](ADOPTION_EVIDENCE.md) guidance. These documents do not represent external approval.

## Outstanding sign-offs for a real release

| Owner / gate | Requirement | Current disposition |
| --- | --- | --- |
| Security and data governance | Customer data classification; default trace and log identifiers; output file access; approved redaction, capture and deletion | **Not approved** |
| Operations | Backup retention, encrypted storage, manual stale-lock handling and Windows NTFS ACLs | **Unapproved policy** |
| Dependency/supply chain | Licence and vulnerability review using approved sources; verify wheel contents and locked dependencies | Automated checks available; formal review outstanding |
| Framework compatibility | Explicitly approved real Strands and LangGraph integrations, including provider errors, rate limits and actual usage | Local deterministic doubles only |
| Adoption | Independent engineering work by two delivery teams and documented measurable outcomes | **Not completed** |
| Release ownership | Review release notes, approve a release from `master`, choose version/tag and distribution targets | **Approval not requested** |

## Controlled candidate preparation

1. Confirm the latest `dev` commit and all open PRs/branches. Pin a single immutable SHA for the candidate.
2. Confirm **7/7 green on that same SHA**, including the complete slow-test gate and both synthetic integration examples. Record the actual CI link and individual test totals.
3. Inspect `CHANGELOG.md`, `AGENTS.md` and the package metadata.
4. Generate one wheel using the locked dependency environment; run the isolated wheel check and inspect the package for private content, cached runs and unexpected files.
5. Prepare a release note and list outstanding approvals; save internal-only evidence outside this public repository.
6. **Stop at a technically validated candidate on `dev`.** A release from `master`, creation of a tag, uploading packages and production claims all require explicit release-owner approval and the relevant security/pilot sign-offs. Synchronising `master` needs only the repository owner's explicit approval and a CI-verified `dev` commit, and completes none of these steps.

**Current decision:** Continue controlled local/synthetic evaluation. This document does not authorise general availability or production customer data.
