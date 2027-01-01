"""Generate mock AET apps and exercise the public AQG regression gate."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "integration" / "aet"


def snapshot(directory: Path) -> dict[Path, str]:
    return {
        path.relative_to(directory): sha256(path.read_bytes()).hexdigest()
        for path in directory.rglob("*") if path.is_file()
    }


def check_app(adapter: str, template: str, factory: str, mapping: list[str]) -> None:
    with TemporaryDirectory(prefix="aqg-aet-") as tmp:
        name = f"generated-{template}"
        project = Path(tmp) / name
        subprocess.run(
            [sys.executable, "-m", "aet_scaffolder.cli", "new", name, "--template", template,
             "--provider", "mock", "--output-dir", tmp],
            check=True, timeout=60,
        )
        is_rag = template.endswith("-rag")
        cases_dir = FIXTURES / (template if is_rag else adapter)
        bridge = cases_dir / "aqg_bridge.py"
        if not bridge.is_file():
            bridge = FIXTURES / adapter / "aqg_bridge.py"
        shutil.copyfile(cases_dir / "cases.jsonl", project / "cases.jsonl")
        shutil.copyfile(bridge, project / "aqg_bridge.py")
        if is_rag:
            fixture = project / "data" / "knowledge.jsonl"
            defects = {
                "defect": ("within 30 days", "within 90 days", "returns-window"),
                "citation-defect": ('"id":"shipping"', '"id":"unrelated-source"', "shipping-time"),
            }
        else:
            fixture = project / "app" / "tools.py"
            defects = {"defect": ('"ORD-1001": "shipped"', '"ORD-1001": "cancelled"', "order-1001")}
        baseline = project / "baseline"
        saved = {}
        # Start each mutation from the clean fixture so failures stay attributable.
        source = fixture.read_text(encoding="utf-8")
        for phase in ("freeze", "repeat", *defects):
            if phase in defects:
                target, replacement, _ = defects[phase]
                if source.count(target) != 1:
                    raise RuntimeError(f"{template}: expected one occurrence in {fixture.name}")
                fixture.write_text(source.replace(target, replacement), encoding="utf-8")
            runs = project / phase
            cmd = [sys.executable, "-m", "agent_quality_gate.cli", "check", "cases.jsonl",
                   "--adapter", adapter, "--agent", factory, *mapping,
                   "--baseline", str(baseline), "--runs-dir", str(runs), "--max-samples", "1", "--strict"]
            if phase == "freeze":
                cmd.append("--update-baseline")
            result = subprocess.run(
                cmd, cwd=project, env={**os.environ, "AET_PROVIDER": "mock", "AWS_EC2_METADATA_DISABLED": "true"},
                text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=240,
            )
            expected_exit, tally = (1, "4/5") if phase in defects else (0, "5/5")
            if result.returncode != expected_exit or f"passed={tally}" not in result.stdout:
                raise RuntimeError(f"{template} {phase}: exit {result.returncode}\n{result.stdout}\n{result.stderr}")
            current = snapshot(baseline)
            if phase == "freeze":
                if not current or not (baseline / "report.md").is_file():
                    raise RuntimeError(f"{template}: baseline missing")
                saved = current
            elif current != saved:
                raise RuntimeError(f"{template} {phase}: baseline changed")
            if phase in defects:
                report, = runs.rglob("comparison.md")
                expected_failure = f"## Newly failing\n\n- {defects[phase][2]} ("
                if "REGRESSION:" not in result.stdout or expected_failure not in report.read_text(encoding="utf-8"):
                    raise RuntimeError(f"{template}: missing expected regression diagnostic")
            print(f"PASS {template} {phase}: {tally}, exit {result.returncode}", flush=True)


if __name__ == "__main__":
    graph_mapping = ["--input-map", "aqg_bridge:graph_input", "--output-map", "aqg_bridge:graph_answer"]
    check_app("langgraph", "tool-agent", "app.workflow:build_graph", graph_mapping)
    check_app("strands", "strands-agent", "aqg_bridge:make_agent", [])
    check_app("langgraph", "langgraph-rag", "app.workflow:build_graph", graph_mapping)
    check_app("langgraph", "llamaindex-rag", "aqg_bridge:build_graph", [])
