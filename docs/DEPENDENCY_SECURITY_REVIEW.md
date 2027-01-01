# AQG 2.2.0: dependency and security self-assessment

**Classification:** Engineering self-review, **not** an independent security certification.  
**Basis:** `pyproject.toml`, `uv.lock`, pinned CI actions, and the redaction, baseline and full-lock advisory checks.

## Dependency inventory

| Fact | Source state |
| --- | --- |
| Locked packages | **127 entries**: one editable AQG project and **126** PyPI registry package versions |
| Source origins | 126 registry entries from `https://pypi.org/simple`; one local editable project entry `.` |
| Version pins | All 126 registry entries have explicit versions and SHA-256 artefact hashes |
| Framework integrations | Optional `strands-agents`, `langgraph`, `langchain-core`, LangChain tracing instrumentation and optional `langchain-aws` |
| Core runtime | Inspect AI, OpenTelemetry SDK, Pydantic, JSON Schema, fsspec and a compatibility-pinned agent-client-protocol |
| Supported Python | **Python 3.11.5+** declared; CI is configured for 3.11 and 3.12 only |
| Licence verification | The lock does not establish licence permissions or transitive licence compatibility; review needed |

`scripts/dependency_inventory.py` checks these sources and hashes. Inventory counts describe **locked variants and optional dependency groups**, not the number of packages installed for every runtime/platform combination.

## Public advisory scans

Two scans cover different package populations, and their results are not interchangeable:

| Scan | Scope | On findings |
| --- | --- | --- |
| `scripts/audit_public_advisories.py` | The exported runtime requirements (all extras, no dev group) for the current interpreter and platform | Records them for triage; the command still succeeds |
| `scripts/audit_all_locked_variants.py` | Every locked PyPI name/version, including dev dependencies and platform/Python alternatives | With `--fail-on-findings`, as in CI, the gate fails |

```sh
uv lock --check
uv run --locked python scripts/dependency_inventory.py --output-dir new-inventory-folder
uv run --locked python scripts/audit_public_advisories.py --output-dir new-advisory-folder
uv run --locked python scripts/audit_all_locked_variants.py --output-dir new-full-lock-advisory-folder --fail-on-findings
```

Both use a pinned public auditor, treat network errors or missing results as errors, and never upgrade or install the audited dependencies. Versions of one package are separated into different audit batches, and every returned package identity is checked against the lock before evidence is written. An empty or duplicated advisory inventory is an invalid scan, **not a clean security result**.

**Important:** Advisory results are date- and source-dependent, and the scans contact external package/advisory services. A clean result does not rule out undisclosed vulnerabilities, malicious packages or licence problems. A status such as `no_known_findings_in_scanned_set` is **not** `security_approved`. Never commit generated results without review.

CI also runs the runtime scan in each supported combination (Windows and Ubuntu, Python 3.11 and 3.12). `scripts/assess_advisory_coverage.py` reconciles the scanned package identities with the complete lockfile and with the installed variants in the platform's CycloneDX evidence, and lists unscanned locked variants and installed-but-unscanned versions. The combined files are kept as `aqg-platform-dependency-review-OS-pyVERSION` for 7 days under the [Actions policy](ACTIONS_HOUSEKEEPING.md).

For a second independent source, or where organisational tooling requires it, export the locked packages in the approved SBOM format and run the organisation's licence and supply-chain tooling.

## Dependency choices made for security

| Choice | Reason | Guard |
| --- | --- | --- |
| Python floor `>=3.11.5`, `soupsieve==4.1` only | On Python 3.11.0-3.11.4 the resolver selected `soupsieve==2.10`, which is affected by [CVE-2026-126190](https://github.com/advisories/GHSA-mmhr-3c5m-f64f) (polynomial-cost selector matching, high, fixed in 4.0), [CVE-2026-126191](https://github.com/advisories/GHSA-6655-6qjp-jx7x) (regex backtracking, high, fixed in 3.0.2) and [CVE-2026-126193](https://github.com/advisories/GHSA-7g44-g9rc-x53w) (recursive selector parsing, medium, fixed in 3.0.2) | `tests/unit/test_python_floor_security.py` and the full-lock scan |
| `langgraph-sdk>=0.4.16` and `langsmith>=0.16.12`; no `orjson` in the lock | orjson 3.13.0 has four advisories (PYSEC-2026-4403 to PYSEC-2026-4406), and no patched orjson release was available on 12 December 2026. These SDK releases use the maintained `meteorjson` fork instead (3.13.0 in the lock) | The full-lock scan |

Sources for the second row: [disclosure](https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/), [SDK migration](https://github.com/langchain-ai/langgraph/pull/10101) and [LangSmith dependency metadata](https://github.com/langchain-ai/langsmith-python/blob/7cff4801efc59c8b45aa74df4873fc1274cdf683/pyproject.toml). The fork has a temporary maintenance horizon (31 May 2027); reassess before then.

With an interpreter older than 3.11.5, upgrade it before setup. Never bypass `uv lock --check`.

## CI action provenance and licence metadata evidence

Every third-party action in `.github/workflows/ci.yml` is pinned to a **full upstream release commit SHA**, checked against the official GitHub tag refs on 15 November 2026:

| Action | Version | Verified commit |
| --- | --- | --- |
| `actions/checkout` | v4.2.2 | `11bd71901bbe5b1630ceea73d27597364c9af683` |
| `actions/setup-python` | v5.6.0 | `a26af69be951a213d495a4c3e4e4022e16d87065` |
| `actions/upload-artifact` | v4.6.2 | `ea165f8d65b6e75b540449e92b4886f43607fa02` |
| `astral-sh/setup-uv` | v6.8.0 | `d0cc045d04ccac9d8b7881df0226f9e82c39688e` |

This removes mutable major-version tags in CI, not the need to review upstream code, transitive action dependencies or future updates.

`scripts/dependency_licence_sbom.py` generates a **review-only** CycloneDX 1.5 inventory of every locked registry variant, with installed/not-installed provenance and licence expressions/classifiers from the current Python environment. CI saves separate manifests for Windows and Linux, Python 3.11 and 3.12. Metadata classifiers do not establish licence permissions, and not every locked variant is installed in each lane. Missing licence metadata, platform selection and mismatched versions are explicit evidence fields.

```sh
uv run --locked python scripts/dependency_licence_sbom.py --output-dir new-review-only-sbom
```

Two packages have no machine-readable licence metadata when installed: `agent-client-protocol==0.12.1` and `tiktoken==0.14.0`. The [security approval handover](SECURITY_APPROVAL_HANDOFF.md) records the licence text comparison for all 52 of their locked distributions. An authorised licence reviewer must still approve policy, exceptions, permitted use and redistribution.

## Security boundaries and remaining findings

| Priority | Boundary or risk | Status / next action |
| --- | --- | --- |
| P1 | Trusted imported Python factories, mappings and scorers execute code in the AQG process | Architecture limitation, **not sandboxed**; require reviewed sources and least-privilege environments |
| P1 | Default logs/traces minimise payloads but retain possible identifiers (case IDs, tool and model names, paths, numerical metadata) | Covered by synthetic sentinel checks; classify outputs before real data |
| P1 | Explicit `--capture-content` persists raw prompts/tool payloads | Opt-in only; define access control, encrypted storage and retention before confidential use |
| P1 | Windows file ACLs and backup storage policy have not been approved | New POSIX snapshots use restricted modes; obtain NTFS ACL policy and retention owner |
| P2 | Baseline activation can briefly remove the active path even when cooperating writers are locked | Cooperating readers consult the previous snapshot during activation; see [resilience](RESILIENCE.md#baseline-readers-during-activation) |
| P2 | Advisory vulnerability and transitive dependency licence review not yet formally signed off | Execute dated scans, triage fixes and document exceptions |
| P2 | CI Actions pinned to verified commit SHAs | Implemented; update pins only after reviewing upstream changes |
| P2 | Live providers, network timeouts, quota handling and real model-usage costs | Require approved provider tests; not exercised by no-cost CI |

## Required release approvals

The **security owner** must approve data classification, provider permissions, log/trace access, backup retention, Windows ACLs and accepted vulnerability findings. The **release owner** must approve any release from `master`, tag, package distribution and intended customer scope. The repository owner may separately approve synchronising `master` from a CI-verified `dev` commit; that is not a release approval. A real **independent pilot** is required to claim multi-team adoption.

**Decision:** Continue synthetic local demonstrations only. No customer data or production use authorised by this self-assessment.
