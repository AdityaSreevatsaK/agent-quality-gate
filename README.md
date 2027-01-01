# Agent Quality Gate (AQG)

**Agent Quality Gate tests AI agents and catches when a change makes them worse, before you ship it.**

You write test cases for your agent and save an approved run as the baseline. After a change, AQG runs the same cases again, reports what got worse and returns a failing exit code. It can only catch problems that your cases cover.

AQG supports **AWS Strands** and **LangGraph**. The examples run locally, with no cloud account, API keys, Docker or WSL.

## Get started

**[Open the simple, step-by-step guide](docs/STEP_BY_STEP.md)**

Start with the **Before you start** section, open Windows PowerShell, and copy the commands for the flow you want.

The guide covers setup, Strands, LangGraph, creating an agent, demonstrations, testing, benchmarks, reports and troubleshooting. All example flows have expected results and output locations.

To test AQG without bringing an application, [generate and evaluate AET tool and retrieval apps](docs/STEP_BY_STEP.md#test-aet-generated-apps).

## What AQG does

| Feature | Purpose |
| --- | --- |
| Agent tests | Check answers, JSON structure and tool use |
| Regression checks | Compare new behaviour against a saved baseline |
| Framework support | Evaluate Strands and LangGraph agents |
| Quality reports | Generate Markdown, HTML and trace summaries |
| Optional advanced checks | LLM judging, quality thresholds and statistics |
| Strict evaluation | Complete matching case/epoch evidence and baseline integrity |
| Execution controls | Optional per-case and supervised whole-run deadlines |
| Dataset preparation | Offline CSV, JSON and JSONL draft import and coverage review |

## More information

- [Current state, roadmap and verification evidence](docs/CURRENT_STATE.md)
- [Architecture](docs/ARCHITECTURE.md) and [technical usage](docs/USAGE.md)
- [Testing and CI](docs/TESTING.md)
- [Leadership demonstration](docs/DEMO.md) and [value assessment](docs/VALUE_ASSESSMENT.md)
- [Security and operational recovery](docs/OPERATIONAL_READINESS.md)
- [Release decision and remaining approvals](docs/RELEASE_DECISION.md)
- [Independent pilot and measured adoption](docs/PILOT.md)
- [Guide for coding agents and maintainers](AGENTS.md)

## Current status

**v2.2.0 is a tested development candidate on `dev`, not an approved production release.**

The shipped examples are synthetic, not evidence of adoption by other teams. Real agent integration requires the application's code and test cases. Security approval is required before testing confidential data. Default redaction still leaves some identifiers and paths in reports.

The [synthetic invoice extraction example](examples/document_extraction/README.md) demonstrates field-level structured checks and deliberate regressions. AQG Studio is planned, not shipped. The repository owner may explicitly approve synchronising `master` from a CI-verified `dev` commit; that is not a release approval.

## Licence

AQG is available under the [MIT licence](LICENSE). Its dependencies keep their own licences.
