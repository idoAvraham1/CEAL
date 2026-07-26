"""Tests for POST /v1/classify-skill (rules + optional mocked LLM)."""

import os

os.environ.setdefault("RAG_EMBEDDER", "hashing")
os.environ.setdefault("RAG_STORE", "memory")

from fastapi.testclient import TestClient

from app.main import app, set_classify_llm_fn

client = TestClient(app)


def _classify(text: str):
    r = client.post("/v1/classify-skill", json={"text": text})
    assert r.status_code == 200, r.text
    return r.json()


def test_shelf_word_problem_is_linear_equations():
    data = _classify(
        "The right shelf has x books. The left shelf has 3 more books than "
        "the right shelf. Together they have 15 books. How many books are "
        "on the right shelf?"
    )
    assert data["skill"] == "linear_equations_one_variable"
    assert data["method"] == "rules"
    assert data["confidence"] >= 0.5


def test_percent_of_number():
    data = _classify("What is 20% of 80?")
    assert data["skill"] == "percent_of_number"


def test_noisy_ocr_geometry_not_percent():
    # Regression: this exact OCR'd geometry problem used to classify as
    # percent_of_number because a stray '%' (in the garbled 'Z2C = %xX')
    # matched a bare-'%' rule. It must resolve to angles_and_triangles.
    ocr = (
        "Example 1 A feachoo.com Find angle x in Fig 6.11. In AABC, "
        "1 WN ZABD = 110\u00b0 D ol , Ac ZA = 50\u00b0 Z2\u00a3C = %xX "
        "We know that, Exterior angle is sum of interior opposite angles "
        "ZABD = ZA + ZC 110\u00b0 = 50\u00b0 + x 110\u00b0 - 50\u00b0 = x "
        "60\u00b0 = x x = 60\u00b0"
    )
    data = _classify(ocr)
    assert data["skill"] == "angles_and_triangles", data
    assert data["method"] == "rules"


def test_stray_percent_without_digit_is_not_percentage():
    # A '%' not adjacent to a digit must not trigger a percentage skill.
    data = _classify("Find angle x where the exterior angle is 110 degrees %xX")
    assert data["skill"] == "angles_and_triangles", data


def test_bare_equals_alone_is_not_linear_equation():
    # An '=' with no solve/variable/equation context should not force
    # linear_equations; geometry signals should dominate.
    data = _classify("Two angles in a triangle are 50 degrees and 60 degrees")
    assert data["skill"] == "angles_and_triangles", data


def test_off_topic_unknown_without_llm():
    set_classify_llm_fn(None)
    data = _classify("Who is the prime minister of Israel?")
    assert data["skill"] == "unknown"


def test_llm_path_when_rules_miss(monkeypatch):
    # A phrasing rules won't catch; inject LLM that returns a valid key.
    def fake_llm(system: str, user: str) -> str:
        return '{"skill": "algebraic_expressions", "confidence": 0.91}'

    set_classify_llm_fn(fake_llm)
    try:
        data = _classify("Expand and tidy: 2(a + 3) + 4a")
        assert data["skill"] == "algebraic_expressions"
        assert data["method"] == "llm"
        assert data["confidence"] >= 0.9
    finally:
        set_classify_llm_fn(None)


def test_llm_invalid_key_normalized_to_unknown():
    def fake_llm(system: str, user: str) -> str:
        return '{"skill": "not_a_real_skill", "confidence": 0.99}'

    set_classify_llm_fn(fake_llm)
    try:
        data = _classify("Expand and tidy: 2(a + 3) + 4a")
        assert data["skill"] == "unknown"
    finally:
        set_classify_llm_fn(None)


def test_similar_triangles_and_square_roots():
    assert _classify("Two similar triangles have corresponding sides 3 and 6")["skill"] == "similar_triangles"
    assert _classify("Simplify the square root of 72")["skill"] == "square_roots"


def test_empty_text_unknown():
    data = _classify("   ")
    assert data["skill"] == "unknown"
    assert data["confidence"] == 0.0
