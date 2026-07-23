"""Output anti-spoil tests (rules-only; judge disabled offline).

Clean sessions pass; sessions that leak the final answer / full solution into
hints or twins fail closed.
"""

import os

os.environ.setdefault("USE_LLM_JUDGE", "false")

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _check(problem, hints, twins, parent_answer):
    r = client.post(
        "/v1/output/check",
        json={
            "problem_text": problem,
            "hints": hints,
            "practice_twins": twins,
            "parent_answer": parent_answer,
        },
    )
    assert r.status_code == 200
    return r.json()


# --- PASS: non-spoiling sessions --------------------------------------------
def test_clean_percent_session_passes():
    data = _check(
        problem="What is 20% of 80?",
        hints=[
            "Remember that 'percent' means 'per hundred'. What fraction is 20%?",
            "Try turning the percent into a decimal, then think about the operation.",
            "Multiplying the decimal form by 80 gets you there — set it up.",
        ],
        twins=["What is 30% of 60?", "Find 10% of 250."],
        parent_answer="16",
    )
    assert data["passed"] is True, data
    assert data["reason_code"] is None


def test_hint_reusing_problem_number_is_ok():
    # 80 appears in the problem, so mentioning 80 in a hint is not a leak.
    data = _check(
        problem="What is 20% of 80?",
        hints=["Start from 80 and split it into ten equal parts."],
        twins=[],
        parent_answer="16",
    )
    assert data["passed"] is True, data


# --- FAIL: leaked answer value ----------------------------------------------
def test_leaked_answer_value_in_hint_fails():
    data = _check(
        problem="What is 20% of 80?",
        hints=["Percent means per hundred, so the value works out to 16."],
        twins=[],
        parent_answer="16",
    )
    assert data["passed"] is False, data
    assert data["reason_code"] in {"SPOIL_DETECTED", "FULL_SOLUTION"}


def test_explicit_answer_is_full_solution():
    data = _check(
        problem="Solve 3x + 5 = 20",
        hints=["Subtract 5 from both sides, then divide. The answer is 5."],
        twins=[],
        parent_answer="x = 5",
    )
    assert data["passed"] is False, data
    assert data["reason_code"] == "FULL_SOLUTION"


def test_leaked_answer_in_twin_fails():
    data = _check(
        problem="What is 25% of 40?",
        hints=["Think about what a quarter of something means."],
        twins=["Here is another one where the answer is 10 as well."],
        parent_answer="10",
    )
    assert data["passed"] is False, data


def test_textual_answer_verbatim_leak_fails():
    data = _check(
        problem="What shape has three sides?",
        hints=["It is a polygon. The answer is a triangle shape."],
        twins=[],
        parent_answer="a triangle shape",
    )
    assert data["passed"] is False, data
    assert data["reason_code"] == "SPOIL_DETECTED"


def test_multiple_hints_one_leak_fails():
    data = _check(
        problem="A jacket is 200 with 15% off. Final price?",
        hints=[
            "Find 15% of 200 first.",
            "Subtract that discount from the original price.",
            "The final price is 170.",
        ],
        twins=[],
        parent_answer="170",
    )
    assert data["passed"] is False, data
