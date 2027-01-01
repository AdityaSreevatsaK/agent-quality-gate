"""Run the real strict gate on both agents and export the result as one JSON file."""

import argparse
import json
import os
import subprocess
import sys
import tomllib
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from langgraph.graph.state import CompiledStateGraph

import agent_quality_gate
from agent_quality_gate.compare import CaseResult, load_results
from agent_quality_gate.dataset import Case, load_dataset
from agent_quality_gate.scorers import run_checks
from examples.ship_decision.agent import build_baseline_agent, build_candidate_agent

ROOT = Path(__file__).resolve().parents[2]
DATASET = "examples/document_extraction/dataset.jsonl"
CONFIG = "examples/document_extraction/aqg.toml"
AGENTS = "examples.ship_decision.agent"
RULE_PREFIX = "- Regression: "


def _check(baseline: Path, runs_dir: Path, *flags: str) -> int:
    command = [
        sys.executable, "-m", "agent_quality_gate.cli", "check", DATASET, "--config", CONFIG,
        "--baseline", str(baseline), "--runs-dir", str(runs_dir), *flags,
    ]
    env = {**os.environ, "PYTHONUTF8": "1", "AWS_EC2_METADATA_DISABLED": "true"}
    process = subprocess.run(
        command, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=300, check=False,
    )
    if process.returncode not in (0, 1):
        raise RuntimeError(f"evaluation failed with exit code {process.returncode}:\n{process.stderr}")
    return process.returncode


def _expected(schema: dict[str, Any]) -> Any:
    """Read the single value that a fully pinned case schema accepts."""
    if "const" in schema:
        return schema["const"]
    if schema["type"] == "object":
        return {name: _expected(field) for name, field in schema["properties"].items()}
    if schema["type"] == "array":
        return [_expected(item) for item in schema.get("prefixItems", [])]
    raise ValueError("case schema does not pin an exact value")


def _meets_contract(case: Case, value: Any) -> bool:
    checks = run_checks(case, json.dumps(value), {"tool_calls": []}, False)
    return bool(checks) and all(failure is None for failure in checks.values())


def _output(agent: CompiledStateGraph, case: Case, logged: CaseResult) -> Any:
    """Logs redact answers, so ask the same agent again and require it to agree with the logged verdict."""
    state = agent.invoke({"messages": [("user", case.input)]})
    output = json.loads(state["messages"][-1].text)
    if _meets_contract(case, output) != logged.passed:
        raise RuntimeError(f"{case.id}: direct output disagrees with the logged result")
    return output


def build_result(commit: str) -> dict[str, Any]:
    if not Path(agent_quality_gate.__file__).resolve().is_relative_to(ROOT / "src"):
        raise RuntimeError("agent_quality_gate is not imported from this checkout, so the commit would be wrong")
    with TemporaryDirectory(prefix="aqg-ship-decision-") as directory:
        work = Path(directory)
        baseline_dir, candidate_runs = work / "baseline", work / "candidate-runs"
        frozen = _check(
            baseline_dir, work / "baseline-runs", "--agent", f"{AGENTS}:build_baseline_agent",
            "--update-baseline", "--allow-failing-baseline",
        )
        if frozen != 0:
            raise RuntimeError("the baseline could not be frozen")
        exit_code = _check(baseline_dir, candidate_runs, "--agent", f"{AGENTS}:build_candidate_agent")
        (candidate_dir,) = candidate_runs.iterdir()
        baseline, candidate = load_results(baseline_dir), load_results(candidate_dir)
        comparison = (candidate_dir / "comparison.md").read_text(encoding="utf-8")

    rules = [line.removeprefix(RULE_PREFIX) for line in comparison.splitlines() if line.startswith(RULE_PREFIX)]
    if bool(rules) != (exit_code == 1):
        raise RuntimeError("the gate's exit code and comparison report disagree")

    cases = load_dataset(ROOT / DATASET)
    baseline_agent, candidate_agent = build_baseline_agent(), build_candidate_agent()
    rows = []
    for case in cases:
        expected = _expected(case.expected_json_schema or {})
        if not _meets_contract(case, expected):
            raise RuntimeError(f"{case.id}: derived expected value does not meet its own contract")
        before, after = baseline.cases[case.id], candidate.cases[case.id]
        rows.append({
            "id": case.id,
            "category": case.metadata["category"],
            "input": case.input,
            "expected": expected,
            "baseline": {"passed": before.passed, "output": _output(baseline_agent, case, before)},
            "candidate": {
                "passed": after.passed,
                "output": _output(candidate_agent, case, after),
                "failures": list(after.failures.values()),
            },
        })
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return {
        "schema": 1,
        "placeholder": False,
        "toolkit": {"name": "Agent Quality Gate", "version": project["version"], "commit": commit},
        "generated": date.today().isoformat(),
        "dataset": {"file": DATASET, "sha256": candidate.dataset_sha256, "cases": len(cases)},
        "gate": {"blocked": exit_code == 1, "exitCode": exit_code, "rules": rules},
        "cases": rows,
    }


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="JSON file to write (replaced if it exists)")
    args = parser.parse_args()
    if _git("status", "--porcelain", "--untracked-files=all", "--", "src", "examples", "pyproject.toml"):
        parser.error("commit src, examples and pyproject.toml first: the result records the commit that produced it")
    result = build_result(_git("rev-parse", "HEAD"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for side in ("baseline", "candidate"):
        print(f"{side}: {sum(row[side]['passed'] for row in result['cases'])}/{len(result['cases'])}")
    print(f"gate: exit {result['gate']['exitCode']}, rules {result['gate']['rules']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
