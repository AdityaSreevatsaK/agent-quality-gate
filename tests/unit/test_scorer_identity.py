"""Strict runs fingerprint custom scorer source, and strict comparison rejects a change or a missing fingerprint."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from agent_quality_gate.cli import main
from agent_quality_gate.scorer_identity import scorer_sha256

REPO = Path(__file__).resolve().parents[2]
SCORER = """from inspect_ai.scorer import CORRECT, Score, accuracy, scorer


@scorer(metrics=[accuracy()])
def lenient():
    async def score(state, target):
        return Score(value=CORRECT)

    return score
"""
EDITED = SCORER.replace("Score(value=CORRECT)", "Score(value=CORRECT if state.output else 'I')")


@pytest.fixture
def fingerprint(tmp_path, monkeypatch):
    """Writes the given modules and fingerprints a reference as a fresh process would."""
    monkeypatch.syspath_prepend(tmp_path)

    def compute(ref: str, **modules: str) -> str:
        for name, source in modules.items():
            (tmp_path / f"{name}.py").write_bytes(source.encode())
            sys.modules.pop(name, None)
        return scorer_sha256(ref)

    yield compute
    for path in tmp_path.glob("*.py"):
        sys.modules.pop(path.stem, None)


def test_fingerprint_follows_source_but_not_line_endings(fingerprint):
    original = fingerprint("fp_direct:lenient", fp_direct=SCORER)

    assert fingerprint("fp_direct:lenient", fp_direct=SCORER.replace("\n", "\r\n")) == original
    assert fingerprint("fp_direct:lenient", fp_direct=EDITED) != original


def test_fingerprint_covers_both_files_of_a_reexported_scorer(fingerprint):
    reexport = "from functools import partial\nfrom fp_impl import lenient\nbound = partial(lenient)\n"
    for name in ("lenient", "bound"):
        ref = f"fp_public:{name}"
        original = fingerprint(ref, fp_impl=SCORER, fp_public=reexport)

        assert fingerprint(ref, fp_impl=EDITED, fp_public=reexport) != original
        assert fingerprint(ref, fp_impl=SCORER, fp_public=reexport + "# rebound\n") != original


def test_scorer_without_readable_source_is_refused(fingerprint):
    with pytest.raises(ValueError, match="cannot read the Python source of scorer math:sqrt"):
        scorer_sha256("math:sqrt")
    generated = "namespace = {}\nexec('def made(): pass', namespace)\nmade = namespace['made']\n"
    with pytest.raises(ValueError, match="fp_generated:made"):
        fingerprint("fp_generated:made", fp_generated=generated)


@pytest.mark.slow
def test_strict_check_names_the_changed_scorer_and_refuses_unfingerprinted_baselines(tmp_path, capsys):
    module = tmp_path / "fp_scorers.py"
    module.write_text(SCORER, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(tmp_path), str(REPO)])}

    def check(baseline: Path, *extra: str) -> tuple[int, str, dict]:
        runs = tmp_path / f"runs-{len(list(tmp_path.glob('runs-*')))}"
        result = subprocess.run(
            [
                sys.executable, "-m", "agent_quality_gate.cli", "check",
                str(REPO / "examples" / "calculator" / "dataset.jsonl"),
                "--agent", "examples.calculator.agent:build_agent", "--strict",
                "--baseline", str(baseline), "--runs-dir", str(runs), *extra,
            ],
            env=env, cwd=tmp_path, capture_output=True, text=True, timeout=120,
        )
        [run_dir] = runs.iterdir()
        [log] = run_dir.glob("*.json")
        comparison = run_dir / "comparison.md"
        text = comparison.read_text(encoding="utf-8") if comparison.exists() else result.stderr
        return result.returncode, text, json.loads(log.read_text(encoding="utf-8"))["eval"]["metadata"]

    baseline = tmp_path / "baseline"
    with_scorer = ["--scorer", "fp_scorers:lenient"]
    code, text, metadata = check(baseline, *with_scorer, "--update-baseline")
    assert code == 0, text
    assert str(tmp_path) not in json.dumps(metadata["strict_manifest"])

    code, text, _ = check(baseline, *with_scorer)
    assert code == 0, text

    module.write_text(EDITED, encoding="utf-8")
    code, text, _ = check(baseline, *with_scorer)
    assert code == 1
    assert "source of custom scorer fp_scorers:lenient changed since the baseline" in text
    assert "policies differ" not in text

    # A baseline from before fingerprints, compared with itself: identical, yet the scorer's identity is unknown.
    [log_path] = baseline.glob("*.json")
    log = json.loads(log_path.read_text(encoding="utf-8"))
    manifest = log["eval"]["metadata"]["strict_manifest"]
    manifest["version"] = 1
    del manifest["scorer_sha256"]
    log_path.write_text(json.dumps(log), encoding="utf-8")
    assert main(["compare", str(baseline), str(baseline), "--strict"]) == 1
    text = capsys.readouterr().out
    assert "baseline: strict manifest has no source fingerprint for its custom scorers" in text
    assert main(["compare", str(baseline), str(baseline)]) == 0

    # Without custom scorers the manifest keeps its original version, so existing baselines stay valid.
    _, _, metadata = check(tmp_path / "plain", "--update-baseline")
    assert metadata["strict_manifest"]["version"] == 1
    assert "scorer_sha256" not in metadata["strict_manifest"]
