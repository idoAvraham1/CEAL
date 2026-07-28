"""Session graph + endpoint tests (offline, FakeContentGenerator — no LLM).

Covers: full session shape, RAG vs generic_fallback grounding, skill alias
resolution, the anti-spoil self-check (golden: no parent answer inside hints),
regeneration give-up behaviour on a persistent leak, and findings-scoped repair.
"""

from app.builder import SessionBuilder, repair_scope
from app.generator import FakeContentGenerator
from app.main import app, set_builder
from fastapi.testclient import TestClient

from shared.schemas import (
    ParsedProblem,
    RagChunk,
    RagContext,
    RevisionFinding,
    SessionBuildRequest,
    SessionRepairRequest,
)


def _builder(**fake_kwargs) -> SessionBuilder:
    return SessionBuilder(generator=FakeContentGenerator(**fake_kwargs))


def _req(skill="percent_of_number", problem="What is 20% of 80?", attempt=None,
         chunks=None, score=0.0, rag_skill=None):
    return SessionBuildRequest(
        parsed_problem=ParsedProblem(problem_text=problem, skill=skill, attempt=attempt),
        rag_context=RagContext(chunks=chunks or [], score=score, skill=rag_skill),
    )


def test_full_session_shape_and_no_spoiler():
    resp = _builder(parent_answer_value="16").build(_req())
    assert len(resp.hints) == 3
    assert [h.level for h in resp.hints] == [1, 2, 3]
    assert len(resp.practice_twins) == 2
    assert resp.parent_answer == "16"
    assert resp.spoil_check_passed is True
    # golden anti-spoil assertion: the parent answer never appears in a hint
    for h in resp.hints:
        assert "16" not in h.text


def test_richer_fields_present():
    resp = _builder(parent_answer_value="16").build(_req())
    # parent-only worked solution is now exposed (was previously dropped)
    assert resp.solution_steps and all(isinstance(s, str) for s in resp.solution_steps)
    assert resp.concept_summary
    # twins carry a difficulty tier
    assert {t.difficulty for t in resp.practice_twins} <= {"warm_up", "at_level", "stretch"}
    assert all(t.difficulty for t in resp.practice_twins)


def test_no_attempt_means_no_diagnosis():
    resp = _builder().build(_req(attempt=None))
    assert resp.diagnosis is None
    assert all(h.targets_mistake is False for h in resp.hints)


def test_attempt_produces_diagnosis_and_targeted_hint():
    resp = _builder(parent_answer_value="16").build(_req(attempt="I subtracted 20 from 80"))
    assert resp.diagnosis is not None
    assert resp.diagnosis.detected is True
    assert resp.diagnosis.misconception
    # hint 1 is flagged as targeting the diagnosed mistake
    assert resp.hints[0].targets_mistake is True
    # and the kid-facing diagnosis still doesn't leak the answer
    assert resp.spoil_check_passed is True
    assert "16" not in resp.diagnosis.misconception


def test_generic_fallback_when_no_rag():
    resp = _builder().build(_req(chunks=[], score=0.0))
    assert resp.grounding.value == "generic_fallback"
    assert resp.rag_hit is False
    # still a complete session
    assert len(resp.hints) == 3 and len(resp.practice_twins) == 2 and resp.parent_answer


def test_rag_grounding_when_relevant():
    chunks = [
        RagChunk(doc_id="pb_percent_of_number", text="Coach percent as per hundred...",
                 skill="percent_of_number", doc_type="playbook", score=0.6),
    ]
    resp = _builder().build(_req(chunks=chunks, score=0.6))
    assert resp.grounding.value == "rag"
    assert resp.rag_hit is True


def test_low_score_rag_is_fallback():
    chunks = [RagChunk(doc_id="x", text="weak", skill="percent_of_number", score=0.1)]
    resp = _builder().build(_req(chunks=chunks, score=0.1))
    assert resp.grounding.value == "generic_fallback"
    assert resp.rag_hit is False


def test_skill_alias_is_resolved():
    resp = _builder().build(_req(skill="percentage"))  # alias -> percent_of_number
    assert resp.skill == "percent_of_number"


def test_unknown_skill_uses_rag_hint():
    chunks = [RagChunk(doc_id="pb", text="...", skill="fraction_operations", score=0.5)]
    resp = _builder().build(
        _req(skill="totally-unknown", problem="add 1/2 + 1/3",
             chunks=chunks, score=0.5, rag_skill="fraction_operations")
    )
    assert resp.skill == "fraction_operations"


def test_anti_spoil_soft_repairs_persistent_leak():
    # Fake always leaks; after regen it still leaks -> soft repair replaces hints.
    resp = _builder(parent_answer_value="99", leak=True).build(_req())
    assert resp.spoil_check_passed is False
    assert resp.soft_repaired is True
    for h in resp.hints:
        assert "99" not in h.text


def test_twin_solution_steps_present():
    resp = _builder(parent_answer_value="16", twin_answer_value="5").build(_req())
    assert all(isinstance(t.solution_steps, list) for t in resp.practice_twins)
    assert all(t.solution_steps for t in resp.practice_twins)


def test_reconcile_fixes_mismatched_parent_answer(monkeypatch):
    """Steps conclude 35 but model filled parent_answer 60 → reconcile to 35."""
    from app.config import settings

    monkeypatch.setattr(settings, "verify_answer", False)

    class MismatchFake(FakeContentGenerator):
        def parent_answer(self, *, problem_text, skill, grounding_context):
            self.parent_answer_calls += 1
            return {
                "parent_answer": "60",
                "solution_steps": [
                    "Width is 7 cm.",
                    "PB = 5 cm.",
                    "Area = 5 × 7 = 35 square cm.",
                ],
                "concept_summary": "Perimeter and area.",
            }

        def twins(self, *, problem_text, skill, grounding_context):
            self.twins_calls += 1
            return [
                {
                    "problem_text": "Warm-up twin.",
                    "parent_answer": "48",
                    "difficulty": "warm_up",
                    "solution_steps": [
                        "length = 12",
                        "remaining area = 5 × 7 = 32 cm²",
                    ],
                },
                {
                    "problem_text": "Stretch twin.",
                    "parent_answer": "7",
                    "difficulty": "stretch",
                    "solution_steps": ["answer = 7"],
                },
            ]

    resp = SessionBuilder(generator=MismatchFake()).build(_req())
    assert resp.parent_answer == "35 square cm"
    assert "35" in resp.solution_steps[-1]
    assert resp.practice_twins[0].parent_answer.startswith("32")
    assert resp.practice_twins[1].parent_answer == "7"


def test_verify_twins_corrects_twin_answers(monkeypatch):
    """When SESSION_VERIFY_ANSWER is on, each twin is re-checked via verify()."""
    from app.config import settings

    monkeypatch.setattr(settings, "verify_answer", True)
    fake = FakeContentGenerator(
        parent_answer_value="16",
        twin_answer_value="5",
        verify_fix_answer="5/3",
    )
    resp = SessionBuilder(generator=fake).build(_req())
    # main + 2 twins
    assert fake.verify_calls == 3
    assert any("Warm-up" in p for p in fake.verify_problems)
    assert any("Stretch" in p for p in fake.verify_problems)
    assert all(t.parent_answer == "5/3" for t in resp.practice_twins)
    # main problem also rewritten by the same fake verify
    assert resp.parent_answer == "5/3"


def test_verify_twins_skipped_when_verify_off(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "verify_answer", False)
    fake = FakeContentGenerator(
        parent_answer_value="16",
        twin_answer_value="5",
        verify_fix_answer="5/3",
    )
    resp = SessionBuilder(generator=fake).build(_req())
    assert fake.verify_calls == 0
    assert all(t.parent_answer == "5" for t in resp.practice_twins)
    assert resp.parent_answer == "16"


def test_user_stuck_revision_reaims_hints():
    from shared.schemas import RevisionFinding, RevisionReason, SessionRevision

    fake = FakeContentGenerator(parent_answer_value="16")
    builder = SessionBuilder(generator=fake)
    rev = SessionRevision(
        reason=RevisionReason.user_stuck,
        findings=[
            RevisionFinding(
                rule="user_feedback",
                severity="info",
                message="I still don't understand how to set up the equation",
                where="overall",
            )
        ],
        prior_session_id="prior-uuid",
        hints_seen=3,
        generation=1,
    )
    resp = builder.build(
        SessionBuildRequest(
            parsed_problem=ParsedProblem(
                problem_text="What is 20% of 80?",
                skill="percent_of_number",
            ),
            rag_context=RagContext(),
            revision=rev,
        )
    )
    assert resp.revision_of == "prior-uuid"
    assert resp.revision_reason == RevisionReason.user_stuck
    assert resp.revision_generation == 1
    assert resp.hints[0].targets_mistake is True
    assert fake.last_revision_notes and "equation" in fake.last_revision_notes
    assert "final answer" not in resp.hints[-1].text.lower() or "16" not in resp.hints[-1].text


def test_endpoint_build_with_injected_builder():
    set_builder(_builder(parent_answer_value="16"))
    client = TestClient(app)
    payload = {
        "parsed_problem": {"problem_text": "What is 20% of 80?", "skill": "percent_of_number"},
        "rag_context": {"chunks": [], "score": 0.0, "skill": None},
    }
    r = client.post("/v1/build", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert len(body["hints"]) == 3
    assert body["grounding"] == "generic_fallback"
    assert body["parent_answer"] == "16"
    # additive fields serialize in the response contract
    assert isinstance(body["solution_steps"], list) and body["solution_steps"]
    assert "concept_summary" in body
    assert body["diagnosis"] is None  # no attempt supplied
    assert body.get("revision_generation", 0) == 0
    assert body.get("soft_repaired") is False
    assert body["practice_twins"][0].get("solution_steps")


def test_repair_scope_hints_vs_twins():
    assert repair_scope([
        RevisionFinding(rule="x", severity="block", message="m", where="hint[2]"),
    ]) == (True, False)
    assert repair_scope([
        RevisionFinding(rule="x", severity="block", message="m", where="twin[1]"),
    ]) == (False, True)
    assert repair_scope([
        RevisionFinding(rule="x", severity="block", message="m", where="hint[1]"),
        RevisionFinding(rule="y", severity="block", message="m", where="twin[2]"),
    ]) == (True, True)
    assert repair_scope([
        RevisionFinding(rule="x", severity="block", message="m", where="overall"),
    ]) == (True, False)
    assert repair_scope([]) == (True, False)


def test_repair_hints_only_keeps_parent_and_twins():
    fake = FakeContentGenerator(parent_answer_value="16", twin_answer_value="7")
    builder = SessionBuilder(generator=fake)
    prior = builder.build(_req())
    assert fake.parent_answer_calls == 1
    hints_before = fake.hints_calls
    twins_before = fake.twins_calls
    parent_before = fake.parent_answer_calls

    repaired = builder.repair(
        SessionRepairRequest(
            prior_session=prior,
            findings=[
                RevisionFinding(
                    rule="full_solution",
                    severity="block",
                    message="states the product",
                    where="hint[3]",
                )
            ],
            generation=1,
        )
    )
    assert fake.hints_calls == hints_before + 1
    assert fake.twins_calls == twins_before
    assert fake.parent_answer_calls == parent_before
    assert repaired.parent_answer == prior.parent_answer == "16"
    assert repaired.solution_steps == prior.solution_steps
    assert repaired.concept_summary == prior.concept_summary
    assert [t.problem_text for t in repaired.practice_twins] == [
        t.problem_text for t in prior.practice_twins
    ]
    assert repaired.revision_of == prior.session_id
    assert repaired.revision_reason.value == "guardrail_failed"
    assert repaired.revision_generation == 1
    assert repaired.session_id != prior.session_id
    assert fake.last_revision_notes and "hint[3]" in fake.last_revision_notes


def test_repair_twins_only_keeps_hints_and_parent():
    fake = FakeContentGenerator(parent_answer_value="16", twin_answer_value="7")
    builder = SessionBuilder(generator=fake)
    prior = builder.build(_req())
    hints_before = fake.hints_calls
    twins_before = fake.twins_calls
    parent_before = fake.parent_answer_calls

    repaired = builder.repair(
        SessionRepairRequest(
            prior_session=prior,
            findings=[
                RevisionFinding(
                    rule="answer_value_leak",
                    severity="block",
                    message="leaks answer",
                    where="twin[1]",
                )
            ],
            generation=1,
        )
    )
    assert fake.hints_calls == hints_before
    assert fake.twins_calls == twins_before + 1
    assert fake.parent_answer_calls == parent_before
    assert [h.text for h in repaired.hints] == [h.text for h in prior.hints]
    assert repaired.parent_answer == prior.parent_answer
    assert repaired.practice_twins  # regenerated (still fake twins)


def test_endpoint_repair():
    fake = FakeContentGenerator(parent_answer_value="16")
    set_builder(SessionBuilder(generator=fake))
    client = TestClient(app)
    built = client.post(
        "/v1/build",
        json={
            "parsed_problem": {
                "problem_text": "What is 20% of 80?",
                "skill": "percent_of_number",
            },
            "rag_context": {"chunks": [], "score": 0.0, "skill": None},
        },
    ).json()
    r = client.post(
        "/v1/repair",
        json={
            "prior_session": built,
            "findings": [
                {
                    "rule": "full_solution",
                    "severity": "block",
                    "message": "too complete",
                    "where": "hint[2]",
                }
            ],
            "rag_context": {"chunks": [], "score": 0.0, "skill": None},
            "generation": 1,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["parent_answer"] == "16"
    assert body["revision_of"] == built["session_id"]
    assert body["revision_generation"] == 1
    assert len(body["hints"]) == 3
