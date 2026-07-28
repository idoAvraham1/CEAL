"""Tests for parent_answer ↔ solution_steps reconcile."""

from app.answer_reconcile import (
    answers_conflict,
    clean_solution_steps,
    extract_final_from_steps,
    reconcile_parent_answer,
)


def test_extract_from_equals_in_last_step():
    steps = [
        "Width w = 7 cm.",
        "PB = 12 - 7 = 5 cm.",
        "Area = PB × BC = 5 × 7 = 35 square cm.",
    ]
    assert extract_final_from_steps(steps) == "35 square cm"


def test_extract_with_unit():
    assert extract_final_from_steps(["Area = 5 × 7 = 35 cm²."]) == "35 cm²"


def test_extract_final_answer_marker():
    assert extract_final_from_steps(["Final answer: 16"]) == "16"


def test_extract_none_when_unevaluated():
    # Expression only — no evaluated terminal value.
    assert extract_final_from_steps([
        "length = 96/8",
        "area = 8 × ((96/8) - 8)",
    ]) is None


def test_reconcile_overwrites_wrong_parent():
    steps = ["… = 5 × 7 = 35 square cm."]
    pa, corrected = reconcile_parent_answer("60", steps)
    assert corrected is True
    assert primary_matches(pa, "35")


def test_reconcile_fills_empty_parent():
    pa, corrected = reconcile_parent_answer("", ["so x = 16"])
    assert corrected is True
    assert pa == "16"


def test_reconcile_keeps_matching_parent():
    pa, corrected = reconcile_parent_answer("35 cm²", ["area = 35 cm²"])
    assert corrected is False
    assert pa == "35 cm²"


def test_reconcile_noop_without_extractable():
    pa, corrected = reconcile_parent_answer("48", ["area = 8 × ((96/8) - 8)"])
    assert corrected is False
    assert pa == "48"


def test_extract_so_number_equals_var():
    """Danny ages step: 'so 16 = x' must yield 16, not x."""
    steps = [
        "Let's denote years as x.",
        "40 + x = 2(12 + x).",
        "Rearranging: 40 - 24 = 2x - x, so 16 = x.",
    ]
    assert extract_final_from_steps(steps) == "16"
    pa, corrected = reconcile_parent_answer("16", steps)
    assert corrected is False
    assert pa == "16"
    # Even if model put parent_answer 'x', keep/fix to 16.
    pa2, corrected2 = reconcile_parent_answer("x", steps)
    assert corrected2 is True
    assert pa2 == "16"


def test_extract_var_equals_number():
    assert extract_final_from_steps(["so x = 16"]) == "16"


def test_answers_conflict_numeric():
    assert answers_conflict("60", "35") is True
    assert answers_conflict("35 cm²", "35") is False
    assert answers_conflict("48", "32 cm²") is True
    assert answers_conflict("16", "x") is False


def test_clean_flipflop_twin_step():
    raw = [
        "length = 12 cm",
        "Area of RSHG = 12 × 4 = 48 cm² is incorrect; correct is: 4 × 8 = 32 cm²",
    ]
    cleaned = clean_solution_steps(raw)
    assert cleaned[0] == "length = 12 cm"
    assert "incorrect" not in cleaned[1].lower()
    assert extract_final_from_steps(cleaned) == "32 cm²"


def test_clean_flipflop_main_monologue():
    raw = [
        "Width = 7 cm.",
        "The area = 5 × 12 = 60 cm² is incorrect; instead, the correct "
        "calculation uses 5 cm and 7 cm, hence area = 5 × 7 = 35 cm².",
    ]
    cleaned = clean_solution_steps(raw)
    assert len(cleaned) == 2
    assert "incorrect" not in cleaned[1].lower()
    assert extract_final_from_steps(cleaned) == "35 cm²"


def primary_matches(text: str, expected: str) -> bool:
    from app.answer_reconcile import primary_number
    return primary_number(text) == expected
