# AQG security approval handover (reviewer worksheet)

See [DEPENDENCY_SECURITY_REVIEW.md](DEPENDENCY_SECURITY_REVIEW.md) for the dependency evidence and [CURRENT_STATE.md](CURRENT_STATE.md) for the project state. Neither is an approval. Reassess the actual lock and licence inventory at the time of sign-off.

**State:** Engineering evidence only. No independent approver has reviewed or signed this.
**Source of truth:** `dev`, `uv.lock` and the [release decision](RELEASE_DECISION.md).
Do not publish real project, user or customer data in issues or CI artefacts.

## 1. Package and public advisory review

- The lock holds **127 records (126 registry versions)**, with minimum Python **3.11.5**. A full-lock scan on 1 January 2027 checked 126/126 versions and reported 0 known public advisories. See [security-driven dependency choices](DEPENDENCY_SECURITY_REVIEW.md#dependency-choices-made-for-security).
- Four CI environments (Windows/Linux, Python 3.11/3.12) each run a pinned public advisory scan of their own runtime selection. Runtime scans exclude development dependencies and unselected Python/OS alternatives.
- `scripts/audit_all_locked_variants.py` checks **all 126 locked registry versions** without installing them. It separates packages with multiple locked versions into non-conflicting requirements batches, includes development-only and other-platform packages, and verifies every auditor-returned identity against the lock. CI retains `aqg-complete-lock-advisories` (JSON and Markdown) for **7 days** under the [Actions retention policy](ACTIONS_HOUSEKEEPING.md).
- **Auditor limitation:** public advisory data cannot rule out unpublished vulnerabilities, compromised packages or malicious behaviour. Successful scanning is not certification.
- **Reviewer action:** inspect actual dated CI artefacts and any reported advisories; document accepted findings and sources in an approved restricted system. Re-run scans before a release decision.

## 2. Why runtime scans miss entries

A runtime-only scan omits some locked versions:

| Package/version | Why runtime audit omitted it | Covered by |
| --- | --- | --- |
| `iniconfig==2.3.1`, `nodeenv==1.12.0`, `pluggy==1.7.0`, `pyright==1.1.414`, `pytest==9.2.0`, `ruff==0.17.4` | Development/test tooling, excluded by `--no-dev` from the runtime export | Covered by complete lock-version audit |
| `colorama==0.4.6` | Windows-only selected dependency, not installed on Linux | Present in Windows lock inventory; also covered by complete audit |
| `pywin32==312` | Windows-only package, not installed on Linux | Windows audit checks it; also complete audit |
| Versions locked for another Python or platform | Different lock variants from the versions selected by the tested runtime | Covered by complete audit |
| `httpx2-jsfetch==1.0` | Not selected/installed in either tested OS environment | Included in full lock-version audit; review its supported platform before deployment |

On Windows, the runtime-only audit includes `pywin32` but not `colorama`, which only the development tools need. This table classifies **selection evidence**, not approved deployment scope or safe package behaviour. Use the exact per-runner JSON evidence for every version and marker; don't infer suitability on untested platforms.

The full-lock audit must return a valid 126/126 result with **zero public findings** under `--fail-on-findings`.
Passing this gate does not certify security or package licences.

## 3. Two packages lacking machine-readable installed licence metadata

Both packages have **no machine-readable licence metadata when installed**. The references below identify the upstream texts used for comparison.

| Package and locked version | Upstream versioned source evidence | Candidate licence, unapproved |
| --- | --- | --- |
| `agent-client-protocol==0.12.1` | [SDK LICENSE at tag 0.12.1](https://github.com/agentclientprotocol/python-sdk/blob/0.12.1/LICENSE), Git blob `d645695673349e3947e8e5ae42332d0ac3164cd7` | Apache License 2.0 |
| `tiktoken==0.14.0` | [LICENSE at tag 0.14.0](https://github.com/openai/tiktoken/blob/0.14.0/LICENSE), Git blob `83ed1036f70d4f419307e8a044a35e163cc35201` | MIT License |

The [archive inventory](evidence/distribution-licences.csv) covers all 50 wheels and both source archives for these two packages in `uv.lock`. Every distribution matched its locked SHA-256. Both agent-client-protocol archives and 43 tiktoken archives included a byte-identical copy of the tagged licence. The seven tiktoken Windows wheels matched after CRLF-to-LF conversion.

To reproduce a row, download its distribution URL, verify its SHA-256 against `uv.lock`, then read the listed licence member from the archive without installing the package. Compare its bytes with the linked upstream tag. The Git blob IDs in the inventory refer to the original member bytes before line-ending conversion.

The security and licence owners still need to assess notices, redistribution obligations and intended organisational use. Repeat the archive comparison when a reviewed version or distribution hash changes.

## 4. CI action provenance

Four action families are pinned to upstream release commit SHAs in `.github/workflows/ci.yml`. The source SHA pins resist mutable tag substitution; they do **not** audit transitive Node dependencies, action runtime compatibility or CI trust boundaries. The release/security reviewer must validate the pinned code, whether fork PR permissions are appropriate and any necessary upgrade.

## 5. Confidential data and Windows permissions

AQG agents are **trusted Python code, not sandboxed**. Do not evaluate untrusted factories or tool providers with elevated privileges. The synthetic CI privacy tests do not prove that arbitrary case IDs, trace paths or tool/model identifiers are anonymised.

Reviewer must approve, in an access-controlled system:

- Input classification, permission to run the agent and outbound provider/network controls.
- Report/trace/baseline/raw `--capture-content` data policy, encryption, access restrictions, retention and deletion.
- Windows NTFS ACLs for generated runs, retained backups and directories, and recovery after a crash.
- Confidential-artefact rules: which summaries (if any) may be retained by GitHub Actions.
- Named security owner, explicit approve/reject decision, date, version/SHA, exceptions and re-review interval.

**Decision is not yet recorded.** Until that happens, use synthetic/local examples only. Do not release from `master`, create a release tag or claim production readiness without explicit release-owner approval. The repository owner may separately approve synchronising `master` from a CI-verified `dev` commit; that is not a release approval.

## 6. External pilot

A release still requires **two independent real delivery-team integrations** and authorised reviews. The author's two sample applications and automated timing reports are technical rehearsals, not evidence of external adoption or human productivity. See [pilot protocol](PILOT.md) and [human timecard](HUMAN_EFFORT_STUDY.md).
