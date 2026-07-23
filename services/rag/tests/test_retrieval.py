"""RAG retrieval tests (offline hashing embedder + in-memory store).

Known skill query -> expected playbook retrieved and high score.
Distractor / off-topic query -> low score so downstream takes fallback.
"""

import os

os.environ.setdefault("RAG_EMBEDDER", "hashing")
os.environ.setdefault("RAG_STORE", "memory")

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)


def _query(problem_text, skill=None, top_k=4, student_grade=None):
    payload = {"problem_text": problem_text, "top_k": top_k}
    if skill:
        payload["skill"] = skill
    if student_grade is not None:
        payload["student_grade"] = student_grade
    r = client.post("/v1/query", json=payload)
    assert r.status_code == 200
    return r.json()


# skill query -> a chunk of that skill should surface in top_k
KNOWN = [
    ("What is 20% of 80?", "percent_of_number"),
    ("Add the fractions 1/2 + 1/3", "fraction_operations"),
    ("Solve 3x + 5 = 20 for x", "linear_equations_one_variable"),
    ("Find the area of a triangle with base 6 and height 4", "perimeter_and_area"),
    ("A right triangle has legs 3 and 4, find the hypotenuse", "pythagorean_theorem"),
    ("Find the mean of 4, 8, and 12", "statistics_measures"),
    ("Simplify the square root of 72", "square_roots"),
    ("Two similar triangles have corresponding sides 3 and 6", "similar_triangles"),
]


@pytest.mark.parametrize("text,expected_skill", KNOWN)
def test_known_skill_retrieved(text, expected_skill):
    # Retrieval hit: the expected skill must appear in the top-k chunks. This is
    # the hit@k the Ragas gate measures, independent of the embedder's absolute
    # score scale (HF in prod scores higher than the offline hashing fallback).
    data = _query(text, top_k=3)
    skills = {c["skill"] for c in data["chunks"]}
    assert expected_skill in skills, (text, data)
    # Known queries must clearly out-score an off-topic distractor.
    distractor = _query("Who is the prime minister of Israel?")
    assert data["score"] > distractor["score"]


@pytest.mark.parametrize("text,expected_skill", KNOWN)
def test_skill_hint_infers_context_skill(text, expected_skill):
    # When the parser passes a skill, RAG echoes the normalized key.
    data = _query(text, skill=expected_skill)
    assert data["skill"] == expected_skill


def test_alias_skill_is_normalized():
    data = _query("What is 20% of 80?", skill="percentage")
    assert data["skill"] == "percent_of_number"


DISTRACTORS = [
    "Who is the prime minister of Israel?",
    "Write a poem about the ocean",
    "What time does the pizza shop close?",
]


@pytest.mark.parametrize("text", DISTRACTORS)
def test_distractor_low_score(text):
    data = _query(text)
    # Off-topic queries should fall below the fallback threshold.
    assert data["score"] < settings.score_threshold, data


def test_topk_respected():
    data = _query("percent discount on a jacket", top_k=3)
    assert len(data["chunks"]) <= 3


def test_primary_skills_have_playbook():
    from shared.skills import primary_skill_keys
    from app.corpus import load_corpus
    from app.config import settings

    docs = load_corpus(settings.corpus_dir)
    playbook_skills = {d.skill for d in docs if d.doc_type == "playbook"}
    missing = [k for k in primary_skill_keys() if k not in playbook_skills]
    assert not missing, f"primary skills missing playbooks: {missing}"


def test_student_grade_is_optional_and_accepted():
    # Omitting student_grade must still work; passing it must not 422.
    base = _query("Solve 3x + 5 = 20 for x", skill="linear_equations_one_variable")
    graded = _query(
        "Solve 3x + 5 = 20 for x",
        skill="linear_equations_one_variable",
        student_grade=8,
    )
    assert base["skill"] == "linear_equations_one_variable"
    assert graded["skill"] == "linear_equations_one_variable"
    assert graded["chunks"]


def test_docs_carry_grade_metadata():
    from app.corpus import load_corpus
    from app.config import settings

    docs = load_corpus(settings.corpus_dir)
    assert docs
    for d in docs:
        assert 1 <= d.grade_min <= d.grade_max <= 12
