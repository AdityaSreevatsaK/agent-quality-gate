"""Preflight CLI contracts: safe defaults, imported references and useful onboarding errors."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from agent_quality_gate import cli


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.delitem(sys.modules, "doctor_example", raising=False)
    (tmp_path / "doctor_example.py").write_text(
        "def build_agent():\n"
        "    raise AssertionError('agent factory must never be executed during preflight')\n"
        "def to_input(question):\n"
        "    return {'question': question}\n"
        "def to_output(state):\n"
        "    return str(state)\n"
        "def scorer():\n"
        "    raise AssertionError('scorer must never be executed during preflight')\n",
        encoding="utf-8",
    )
    (tmp_path / "dataset.jsonl").write_text(
        '{"id": "case-1", "input": "synthetic question", "expected_output": "synthetic answer"}\n',
        encoding="utf-8",
    )
    return tmp_path


def test_doctor_checks_imports_and_dataset_without_running_agent_or_creating_runs(project, capsys):
    args = [
        "doctor", "dataset.jsonl", "--adapter", "langgraph",
        "--agent", "doctor_example:build_agent",
        "--input-map", "doctor_example:to_input",
        "--output-map", "doctor_example:to_output",
        "--scorer", "doctor_example:scorer",
    ]
    assert cli.main(args) == cli.EXIT_OK
    output = capsys.readouterr()
    assert "OK dataset: 1 valid case(s); adapter: langgraph" in output.out
    assert "PASS: preflight complete" in output.out
    assert "no agent factory, evaluation, or model was executed" in output.out
    assert not output.err
    assert not (project / "runs").exists()


def test_doctor_loads_config_and_explains_when_langgraph_mappers_may_be_required(project, capsys):
    config = project / "aqg.toml"
    config.write_text('adapter = "langgraph"\nagent = "doctor_example:build_agent"\n', encoding="utf-8")
    assert cli.main(["doctor", "dataset.jsonl", "--config", str(config)]) == cli.EXIT_OK
    found = capsys.readouterr()
    assert "OK agent: doctor_example:build_agent" in found.out
    assert "--input-map module:function" in found.err
    assert "--output-map module:function" in found.err


def test_doctor_reports_misspelt_application_module_without_creating_run_directory(project, capsys):
    code = cli.main(["doctor", "dataset.jsonl", "--agent", "missing_aqg_doctor_mod:build_agent"])
    assert code == cli.EXIT_ERROR
    assert "working directory and module path" in capsys.readouterr().err
    assert not (project / "runs").exists()


def test_doctor_rejects_invalid_dataset_before_importing_agent(project, capsys):
    bad = project / "invalid.jsonl"
    bad.write_text('{"id":"same","input":"q"}\n{"id":"same","input":"q2"}\n', encoding="utf-8")
    result = cli.main(["doctor", str(bad), "--agent", "missing_aqg_doctor_mod:build_agent"])
    assert result == cli.EXIT_ERROR
    err = capsys.readouterr().err
    assert "duplicate case ids" in err
    assert "cannot import module" not in err
    assert not (project / "runs").exists()


def test_doctor_cli_flags_override_config_without_executing_agent(project, capsys):
    config = project / "aqg.toml"
    config.write_text('agent = "missing_aqg_doctor_mod:build_agent"\n', encoding="utf-8")
    assert cli.main([
        "doctor", "dataset.jsonl", "--config", str(config),
        "--agent", "doctor_example:build_agent",
    ]) == cli.EXIT_OK
    assert "OK agent: doctor_example:build_agent" in capsys.readouterr().out


def test_doctor_rejects_wrong_adapter_for_mapper_before_any_import(project, capsys):
    with pytest.raises(SystemExit) as caught:
        cli.main([
            "doctor", "dataset.jsonl", "--agent", "doctor_example:build_agent",
            "--adapter", "strands", "--input-map", "doctor_example:to_input",
        ])
    assert caught.value.code == 2
    assert "--adapter langgraph" in capsys.readouterr().err
    assert not (project / "runs").exists()


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("raise SystemExit(0)\n", "sys.exit()", id="exit_zero"),
        pytest.param("raise SystemExit('SECRET')\n", "sys.exit()", id="exit_message"),
        pytest.param("raise KeyError('SECRET')\n", "KeyError", id="unexpected_exception"),
        pytest.param("class Fatal(BaseException): pass\nraise Fatal('SECRET')\n", "Fatal", id="base_exception"),
        pytest.param("x = 1\nSECRET = = 2\n", "aqg_failing_mod.py:2", id="syntax_error"),
    ],
)
def test_failure_while_importing_the_agent_is_one_error_line_without_its_message(project, capsys, source, expected):
    """An escaping exception would exit 0 (SystemExit) or 1, which CI reads as success or regression."""
    (project / "aqg_failing_mod.py").write_text(source, encoding="utf-8")

    assert cli.main(["doctor", "dataset.jsonl", "--agent", "aqg_failing_mod:build_agent"]) == cli.EXIT_ERROR
    [line] = capsys.readouterr().err.splitlines()
    assert line.startswith("error:") and expected in line
    assert "SECRET" not in line
