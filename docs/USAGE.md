# AQG usage

**Start here for complete copy-and-run procedures:** [step-by-step workflows](STEP_BY_STEP.md). The quickstart focuses on Windows PowerShell, one-command framework examples, an offline starter and output locations. For Linux/macOS initial setup see [onboarding](ONBOARDING.md).


## Agent factories

Provide `module:function` through `--agent`, or in a TOML configuration. The function must construct an independently usable Strands agent or local LangGraph graph for each evaluation. References use a Python-importable dotted module and a single callable attribute, for example `agent:build_agent` when running from the application directory. Invalid reference syntax is rejected before a run directory is created. A missing application module is reported with a working-directory hint; missing dependencies imported by the application are reported separately.

## Datasets

Use one JSON object per line with a unique `id` and an `input`. Optional expectations include `expected_output`, `output_contains`, `output_not_contains`, `expected_json_schema`, `expected_tool_calls`, `expected_tools`, `forbidden_tools`, `tool_order`, `expected_tool_args` and `expect_interrupt`. Invalid `expected_json_schema` definitions fail during dataset validation, before agent execution.

### How values are compared

- `expected_output`: when both sides are plain numbers they are compared exactly, at any length, so `42` equals `42.0` and `1e3` equals `1000`. Anything else is compared as text, ignoring case, repeated whitespace and trailing full stops. A value with leading zeros or underscores (`007`, `1_000`) is an identifier, not a number, and `inf` and `nan` are only ever text.
- Tool arguments: `1` equals `1.0`, but `true` and `false` never equal a number, at any nesting level, for both `exact` and `subset` matching.
- `expected_json_schema`: an answer with a repeated object key or a non-finite number (`NaN`, `Infinity`, or one too large to represent, such as `1e999`) fails the check.
- Dataset lines with a repeated key or a non-finite number are rejected with their line number, because either could silently drop or change an expectation. A UTF-8 byte order mark is accepted.
- Judge files (`--golden` and `--judge-rubric`) follow the same rules: a repeated key or a non-finite number is rejected before the run starts, and a UTF-8 byte order mark is accepted.

**Behaviour change:** earlier versions compared outputs as floating-point numbers (`007` matched `7`, and long IDs matched when only their last digits differed), treated `true` as `1` in tool arguments, and accepted the JSON described above. These rules apply to every new run, strict or not. Scores already recorded in a baseline are never recalculated, so a case that passed only under the old rules is reported as newly failing. Correct the agent or the expectation, then review and record a new baseline. Dataset fingerprints do not change.

## Commands

`aqg init PATH`: create a starter agent and dataset.

`aqg run DATASET --agent module:factory --adapter strands`: evaluate an agent.

`aqg check DATASET ... --baseline PATH --update-baseline`: create or update a baseline after validating the target path. An update retains the previous baseline at a sibling `.NAME.aqg-backup-*/previous` path and rejects unrelated files. Backups are not deleted automatically. On POSIX, newly frozen snapshot folders and files are restricted to owner-only permissions; Windows ACL configuration still needs review. Do not point this command at unrelated user data or run concurrent writers. Without `--strict`, a run in which every case failed with an agent or sample error is still frozen, but a warning is printed: a later run that fails the same way would compare as OK. With `--strict` such a run is refused.

`aqg check DATASET ... --baseline PATH`: compare the latest evaluation with the saved baseline.

`aqg backups BASELINE`: read-only inventory of previously retained baseline folders. It never deletes, edits or restores data. Inspect each listed backup's contents, access permissions, ownership and retention policy before manually removing anything.

`aqg compare BASELINE CURRENT`: compare two existing logs or run directories.

`aqg report RUN`: render a Markdown summary.

`aqg export report.md --format html`: create a self-contained HTML report. PDF requires a local supported Chromium browser.

`aqg export`, `aqg compare --output` and the `comparison.md` of `aqg check` replace an earlier report only after the new file is fully written. Symlinks are followed, permission bits are kept and read-only files are refused, but hard links, ownership and ACLs are not preserved. A killed process can leave a `.aqg-*.tmp` file with report content beside the report; delete it once no AQG command is running.

For evaluations with multiple epochs, the existing estimated cost describes a normalised single pass through the cases. Reports additionally show summed provider-reported tokens across all epochs and an estimated total evaluation cost when every epoch supplies both token counts. Partial usage produces an explicit `n/a` total instead of silently treating missing usage as zero. These are estimates based on user-supplied USD prices, not billing records.

Use `aqg --help` and `aqg COMMAND --help` for all flags.

## Local smoke checks

```sh
uv run --locked python scripts/check_examples.py
```

All sample models run locally. Never enable a live-agent factory or a paid judge in automated CI without explicit approval.


### Strict regression gates

Use `aqg check DATASET --config aqg.toml --baseline baseline --strict --update-baseline`
to create a strict baseline, then repeat without `--update-baseline`.
Use `aqg compare BASELINE CURRENT --strict` for offline comparison.
Strict mode requires a meaningful deterministic assertion or a configured judge/custom
scorer, complete case/epoch coverage, matching dataset fingerprints and matching
evaluation policy (adapter, mappings, scorer references and source, judge provenance and epochs).
Skipped or conflicting judges are evaluation errors, except an expected interrupt
with deterministic checks. Two expectations do not count as a meaningful assertion
on their own: `expect_interrupt: false`, because an unexpected interrupt already fails
every case, and an `expected_json_schema` that is empty or holds only annotations such as
`$schema`, `title` or `description`, because it checks only that the answer is valid JSON.
Failing strict baselines require explicit
`--allow-failing-baseline`. Strict mode requires redacted runs and a newly created
strict baseline; legacy logs remain supported by non-strict comparisons.
Do not edit the dataset while a strict run is starting: if it changes between the
coverage check and building the samples, the run exits 2 before any agent runs.

A strict run also records a SHA-256 fingerprint for each custom scorer. It covers two
files, which are often the same one: the module named in `--scorer`, and the file that
defines the scorer if it is re-exported, decorated or wrapped in a `partial`. Line
endings are normalised, and neither paths nor source text are recorded.

- If either file changes, `aqg check --strict` exits 1 and the comparison names the
  scorer. Any edit to the file counts, including a comment. Review the change, then
  record a new strict baseline.
- A strict baseline that used custom scorers before fingerprints existed is refused
  with its own message until a new one is reviewed and recorded. Strict baselines
  without custom scorers stay valid.
- A scorer whose Python source cannot be read, such as a compiled extension, makes the
  strict run exit 2.
- **Not covered:** other modules that the scorer imports, data files it reads and
  installed dependencies. A change there can alter scores without a mismatch, so keep
  scoring logic in the scorer's own module and review the rest separately.


### Baselines from before the rename

AQG was called AEA (`aea`, `agent_accelerator`) before its rename in December 2026. Strict and non-strict baselines made under the old name still compare normally, and any TOML file name works with `--config`. The exceptions:

- **Custom scorers in strict mode:** changing `agent_accelerator` imports to `agent_quality_gate` in a scorer's
  file changes its source fingerprint, so the comparison exits 1 and names the scorer. Review the change, then
  record a new strict baseline.
- **Offline judge in strict mode:** the judge is now `mockllm/aqg-judge-double`, so a strict baseline judged by
  the old double is refused with `strict evaluation policies differ`. Record a new one. The old judge name is
  not recognised, and a run that uses it gets judge errors, not passes.
- **Environment variables:** `AEA_BROWSER` is ignored; set `AQG_BROWSER`. The live calculator example and new
  starter agents read `AQG_MODEL_ID`, and otherwise use their default model. Starter agents that you already
  created keep reading `AEA_MODEL_ID`.
- **Interrupted updates:** `aqg backups` also lists old `.NAME.aea-backup-*` folders, and an update is refused
  while an old `.NAME.aea-update.lock` remains. Reads do not follow an old handover pointer, so recover the
  baseline [manually](OPERATIONAL_READINESS.md#aqg-stopped-unexpectedly-manual-recovery) first.


### Execution limits and input size

Use `--case-timeout SECONDS` on `aqg run` or `aqg check` to set Inspect's
per-sample clock-time limit. A sample stopped by an execution limit is an
execution error, not a quality pass. Strict gates also reject recorded
agent/execution errors even if an imperfect baseline was acknowledged.
Strict comparisons record the chosen timeout in the evaluation manifest.
This is cooperative execution control, not an OS-level kill guarantee for
blocking synchronous code or external child processes. To limit the whole run,
with best-effort termination of the worker process tree, use the
[whole-run deadline](#whole-run-deadline) described below.
JSONL dataset loading is capped at 64 MiB by default; library callers may
supply an explicit `max_bytes` to `load_dataset`. Invalid UTF-8 is rejected
without quoting input bytes.


### When a tool returns an error

A tool error is a tool call whose result the framework marks as an error, for example
because the tool raised an exception and the framework passed that to the model.

- **Cases that check only tool use fail** if any observed tool call returned an error, even
  if a retry then succeeded. The reason names the tools, for example `tool_errors: 1 of 1
  tool call(s) returned an error: ['get_order_status']`. This covers every tool check:
  `expected_tool_calls`, `expected_tools`, `tool_order`, `forbidden_tools`,
  `max_tool_calls` and `expected_tool_args`.
- **Cases that also check the result are judged on that**, because an agent may handle
  a tool error well. These are `expected_output`, `output_contains`, `output_not_contains`,
  `expected_json_schema` and `expect_interrupt: true`. An empty list, a schema with only
  annotations and `expect_interrupt: false` check nothing, so they do not count.
- **Judges and custom scorers do not change this rule.** They score the case separately.
- **Not errors:** a call whose result was not recorded is unknown and does not fail the
  case by itself. A tool that returns an error text as a normal result is not detected.

If a case expects a tool error, add a check of the answer the agent should give.

**Behaviour change:** these cases used to pass, and the error was only counted in the
report. Recorded baseline scores are never recalculated, so such a case is reported as
newly failing, with or without `--strict`. Existing baselines stay valid and comparable.
Fix the tool or add a check of the answer, then review and record a new baseline.


### Tool calls the LangGraph adapter can see

The adapter reads tool calls from the AI messages (`AIMessage.tool_calls`) that the
graph's nodes, subgraphs and tasks write, under any state key. It also notices when a
LangChain tool runs that no AI message reports, including a tool called inside another tool.

- **Unknown is not zero:** if a graph writes no AI message, or runs such an unreported
  tool, its tool calls are unknown. Reports show `n/a`, and every tool check of the
  case fails and says so, including `forbidden_tools`, `max_tool_calls: 0` and
  `expected_tool_calls: []`. Cases without tool checks are not affected.
- **A real zero:** a graph that writes AI messages without tool calls counts as 0. So
  does a graph with a `messages` channel that stops at an interrupt before any node
  finishes, such as an approval gate.
- **Not detected:** a plain Python function called in a node looks like any other code.
  If the graph also writes AI messages, or stops at the interrupt described above, that
  call is missing from the count. The same holds for a LangChain tool that runs without
  LangChain's callbacks, for example in a thread the node starts itself.

To make a call visible, let the node that runs the tool also write the call. Declare a
state key for messages if the graph has none:

```python
call = {"name": "get_order_status", "args": {"order_id": order_id}, "id": "call-1"}
return {"answer": answer, "messages": [AIMessage(content="", tool_calls=[call])]}
```

If you cannot change the application, do this in a bridge: a separate factory for
evaluations that wraps the graph and writes the calls that really happened. Once a graph
writes AI messages, it must report every call.

**Behaviour change:** these calls used to be recorded as 0, so "no tool" checks could
pass although a tool ran. A case that passed only for that reason is now newly failing
against its old baseline. Make the calls visible or remove the check, then review and
record a new baseline.


### Step limit for LangGraph agents

The LangGraph adapter stops a case when one graph run in it needs more than 100
steps, so that an agent that loops does not keep calling its model. A step is one
LangGraph superstep: an agent that alternates model and tool steps gets about 50
rounds, and nodes that run in parallel share a step.

- **Result:** the case gets the agent error `StepLimitError` and fails, its tool
  calls so far are kept, and the next case runs. This holds even if the application
  catches the error and answers anyway. Exit codes are unchanged.
- **Subgraphs:** each subgraph run has its own count of 100, including one that a
  node or tool invokes, so a case with many subgraph runs can take more steps in total.
- **The application's own `recursion_limit`:** a lower one still applies, to the graph
  or to a subgraph, and LangGraph handles it as usual. A higher one has no effect
  beyond 100 steps.
- **No override:** there is no option to raise the limit. `recursion_limit` in a
  case's `config` has no effect, because `config` sets only LangGraph's `configurable`
  values.
- **Not covered:** a loop inside a single step, such as a `while` loop in a node or in
  a Functional API entrypoint, and a subgraph that a node runs without passing on
  LangChain's callbacks, for example in a thread it starts itself. Use
  `--case-timeout` or `--run-timeout` as well.

The Strands adapter has no step limit.


### Whole-run deadline

`aqg run DATASET --config aqg.toml --run-timeout 300` or the same flag on
`aqg check` starts evaluation and reporting in a fresh supervised Python
worker. Comparison and baseline activation stay in the parent, so a timed-out
worker cannot activate a new baseline via the AQG CLI. This mode disallows
raw content capture. On POSIX the supervisor kills the worker's process
group; on Windows it attempts taskkill /T /F and falls back to killing the
direct worker. Detached processes and arbitrary application side effects are
not contained. This is not a sandbox, network restriction or security
approval. The deadline covers the worker, not subsequent baseline activation.
Strict manifests record the optional whole-run deadline; use the same value
for strict comparison runs.


### Versioned evaluation configuration (schema 1)

Existing flat TOML files remain supported. To share evaluation and gate
settings, declare an integer `schema_version = 1`:

```toml
schema_version = 1
adapter = "strands"
agent = "examples.calculator.agent:build_agent"

[evaluation]
epochs = 1
max_samples = 1
case_timeout = 30
run_timeout = 300

[gate]
strict = true
max_new_failures = 0
max_pass_rate_drop = 0.0
max_error_rate_increase = 0.0
min_case_pass_rate = 1.0
```

Optional evaluation keys: `scorer` (array of factory references), `judge`,
`golden`, `judge_rubric`, `judge_baseline`. Judge paths in TOML are relative
to the configuration file; CLI paths and the positional dataset remain
relative to the current directory. Optional gate key `max_p_value` is in
(0, 1). Explicit flags override the corresponding configured values, including
`--no-strict` and replacement of the entire scorer list by explicit
`--scorer` flags. Unspecified settings use existing defaults.

`doctor` validates the full configuration and checks configured factory
references without invoking factories. `run` applies execution settings and
strict mode but not comparison thresholds; `check` applies both sections.
`compare` still takes explicit threshold flags. A configured judge can make
provider calls during evaluation, so review the chosen model before running.
Credentials, raw content capture and baseline activation are not TOML settings.


### Prepare a draft dataset locally

`aqg prepare-dataset cases.csv` previews structural coverage without writing
anything or executing an agent. Use `--output draft.jsonl` to create a new
JSONL file, and `--require-assertions` to reject cases without deterministic
assertions or with empty inputs.

CSV supports exactly the required columns `id,input` and optional
`expected_output,category` (the latter becomes metadata). Blank CSV expected
outputs are treated as missing; use JSON if an explicitly empty expected
answer is intentional. JSON accepts an array of full AQG case objects;
JSONL accepts the existing case format. IDs must be unique and nonblank.
The preview prints counts, not prompts or answer values. Repeated input
counts are informational, because different contracts can share an input.

An output is always a **draft**, never approved ground truth. Review expected
answers, negative and boundary scenarios, tool contracts and coverage before
freezing a baseline. The tool does not call models, invent answers or generate
test cases. Output must be a new .jsonl file in an existing directory; existing
files and symbolic links are rejected. Use a private trusted local directory
and approved synthetic data. POSIX output is owner-only; Windows ACLs and
concurrent hostile filesystem changes are outside this guarantee.


### Document extraction demonstration

See [synthetic invoice extraction](../examples/document_extraction/README.md)
for a 20-case offline structured-output example with exact field contracts,
missing-field handling and a deliberately defective regression run.

[Would you ship it?](../examples/ship_decision/README.md) reuses those cases to
show the strict gate blocking a candidate whose overall score improved.
