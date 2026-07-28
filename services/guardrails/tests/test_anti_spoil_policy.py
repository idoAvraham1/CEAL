"""Shared anti-spoil policy loader + judge finding parse (offline)."""

import os

os.environ.setdefault("USE_LLM_JUDGE", "false")

from shared.anti_spoil import load_anti_spoil_policy
from app.judge import _parse_findings, _output_system


def test_policy_file_loads_and_mentions_ladder():
    text = load_anti_spoil_policy()
    assert "Progressive hint ladder" in text
    assert "FULL_SOLUTION" in text
    assert "PASS" in text
    assert "FAIL" in text


def test_output_system_embeds_shared_policy():
    system = _output_system()
    assert "anti-spoil" in system.lower() or "ANTI-SPOIL" in system or "Progressive hint ladder" in system
    assert "hint[i]" in system or "hint[3]" in system or "findings" in system


def test_parse_findings_sets_where_field():
    findings = _parse_findings(
        [{"where": "hint[3]", "rule": "full_solution", "message": "states 40"}]
    )
    assert len(findings) == 1
    assert findings[0].rule == "full_solution"
    assert findings[0].where == "hint[3]"
    assert "40" in findings[0].message
    assert not findings[0].message.startswith("hint[3]:")


def test_parse_findings_lifts_where_from_message():
    findings = _parse_findings(
        [{"rule": "full_solution", "message": "hint[2]: derived width 7"}]
    )
    assert findings[0].where == "hint[2]"
    assert "7" in findings[0].message
