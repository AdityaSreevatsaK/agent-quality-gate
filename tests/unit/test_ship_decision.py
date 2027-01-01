"""The ship-decision demonstration: a higher score must not hide a newly broken identifier."""

import json
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.slow
def test_strict_gate_blocks_a_candidate_with_a_better_overall_score(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from examples.ship_decision.export import build_result

    result = build_result("0" * 40)
    cases = result["cases"]
    passed = {
        side: Counter(case["category"] for case in cases if case[side]["passed"])
        for side in ("baseline", "candidate")
    }
    assert (passed["baseline"].total(), passed["candidate"].total()) == (18, 19)
    assert (passed["baseline"]["identifier"], passed["candidate"]["identifier"]) == (2, 1)

    (broken,) = [case for case in cases if not case["candidate"]["passed"]]
    assert broken["id"] == "leading_zero"
    assert broken["baseline"]["passed"]
    assert broken["expected"]["invoice_id"] == "0007"
    assert broken["candidate"]["output"] == {**broken["expected"], "invoice_id": "7"}

    # Only the new-failures rule fires, so no score-based rule would have stopped this release.
    assert result["gate"] == {"blocked": True, "exitCode": 1, "rules": ["1 case(s) newly failing (allowed 0)"]}

    published = json.dumps(result)
    assert "latency" not in published
    assert str(ROOT) not in published and ROOT.as_posix() not in published
