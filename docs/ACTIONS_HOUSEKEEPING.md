# GitHub Actions housekeeping

## Policy

Keep all seven AQG CI jobs (four OS/Python lanes, examples, regression/wheel and onboarding). PRs into `master` run the same full CI as PRs into `dev`; pushes to `master` start no run, so the evidence for a synchronisation is its PR run. Preserve dependency, security, privacy, conformance, regression, packaging and evidence contracts. No paid runners, paid model calls, storage purchase or new background cleanup service. Review inventory at the start and close of material work.

| Evidence class | Retention | Reason |
| --- | --- | --- |
| Synthetic benchmark, controlled-pilot summary, scripted onboarding timings | 1 day | Routine review; reproducible with the documented scripts |
| Combined platform BOM, licence, advisory and coverage review | 7 days | Dated security evidence for reviewer inspection |
| Combined release lock inventory and runtime advisory scan; full-lock advisory result | 7 days | Preserve security review and failure diagnostics |
| Longer retention | Explicit justified exception only | Approved audit/recovery/release requirements |

The four platform lanes each upload one combined archive; release inventory and runtime advisory output share an archive. The complete lock advisory archive remains separately identifiable. Each successful full run produces 9 archives. Record relevant reviewed evidence before expiry; do not store raw inputs or credentials.

Cancel superseded PR runs using the PR-number concurrency group; integrated dev runs have their own commit-keyed group and are not cancelled by PR updates. Keep PR and post-merge validation distinct. All setup-uv jobs disable persistent cache explicitly, including the fresh onboarding lane. Dependency lock checks and clean installs remain mandatory. Runner-local temporary data is not a remote cache. No change to branch protection or release authority.

## Owner-authorised maintenance procedure

Use the repository Actions and cache views or an authenticated local GitHub CLI session scoped to this repository. Obtain fresh read-only inventory first:

```powershell
$repo = 'AdityaSreevatsaK/agent-quality-gate'
gh api --paginate "repos/$repo/actions/artifacts?per_page=100" --jq '.artifacts[] | {id,name,size_in_bytes,expired,created_at,workflow_run}'
gh api --paginate "repos/$repo/actions/caches?per_page=100" --jq '.actions_caches[] | {id,key,ref,size_in_bytes,last_accessed_at}'
gh api --paginate "repos/$repo/actions/runs?per_page=100" --jq '.workflow_runs[] | {id,path,head_branch,head_sha,status,conclusion}'
```

Review each candidate against open PRs, active runs, latest green integration, linked audit/release evidence and actual retention. Keep referenced evidence, current runs and necessary caches. Use explicit reviewed IDs only: `gh api --method DELETE "repos/$repo/actions/artifacts/ID"`, `gh api --method DELETE "repos/$repo/actions/caches/ID"` or `gh run delete ID --repo $repo`. Replace ID with a verified numeric identifier; never bulk-delete by age or workflow name alone. Deleting runs also removes their logs and attached artefacts. Do not change or delete master. Re-list after each batch, record confirmed deletions and compressed bytes removed separately from estimated future retention savings; billing updates may lag. If access is blocked, report it, retain evidence and use ordinary expiry.
