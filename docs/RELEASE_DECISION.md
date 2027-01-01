# AQG v2.2.0: Release decision

**Decision:** **Release NOT APPROVED.** Version 2.2.0 is a development candidate.  
**Scope:** Local demonstrations and synthetic evaluation only.

## Evidence required for a decision

A release decision must name one exact `dev` commit and the CI run for that commit. All of the following must pass on it:

| Check | How to verify |
| --- | --- |
| Windows and Linux, Python 3.11/3.12 | Four CI lanes, or `uv run --locked python scripts/run_checks.py` locally |
| Offline examples, fresh onboarding and release tests | The other three CI jobs |
| Slow CLI and framework acceptance | `uv run --locked python scripts/run_checks.py --slow` |
| Public dependency advisories | `scripts/audit_all_locked_variants.py --fail-on-findings` over every locked registry version |
| Distribution | `uv build --wheel`, then `scripts/check_distribution.py` |

These are self-authored, synthetic engineering tests. Public vulnerability feeds cannot establish complete security assurance. See the [release-candidate checklist](RELEASE_CANDIDATE_CHECKLIST.md) for the full list.

## Release blockers

| Requirement | State | Who must complete it |
| --- | --- | --- |
| Existing independent Strands application pilot | Not done | An engineer outside AQG's development |
| Existing independent LangGraph application pilot | Not done | An engineer outside AQG's development |
| Measured onboarding effort and regression evidence | Not done | Those engineers and team reviewers |
| Live Strands/LangGraph provider runs: errors, latency, rate limits, usage and cost | Not done | Authorised engineers with approved credentials, outside the no-cost CI |
| Third-party licence permissions, confidential-data policy, Windows NTFS permissions, retention and provider access | Not approved | Authorised security, licence and data owners |
| Final release decision for the reviewed commit | Not approved | Authorised release owner |

**No independent engineers or approved security reviewers are currently available.** They cannot be replaced with a synthetic rehearsal or an automated sign-off. These conditions are deferred, not waived.

## Exact next steps when reviewers are available

1. Ask the two independent engineers to use [the step-by-step guide](STEP_BY_STEP.md) on their existing Strands and LangGraph applications with **approved synthetic inputs**. Record actual setup effort and regression results in [the pilot worksheet](PILOT_EVIDENCE_TEMPLATE.md).
2. Give the authorised reviewers [the security approval worksheet](SECURITY_APPROVAL_HANDOFF.md) and CI evidence. Require written decisions on third-party package licences, data handling, access, retention and permitted deployment scope.
3. Obtain an explicit release-owner decision referencing a **newly verified `dev` commit** and its green CI run. Only then consider a release PR to `master`, a version tag or distribution.

**Until all three steps are completed:** Do not merge `dev` into `master` as a release, tag a release, publish a package, evaluate confidential data or claim independent adoption.

## Branch synchronisation is not a release

With the repository owner's explicit approval, `master` may be synchronised from a CI-verified `dev` commit so that the default branch shows current source. This does not approve v2.2.0 for release or complete any step above. All release, tag, package, confidential-data and adoption conditions still apply.
