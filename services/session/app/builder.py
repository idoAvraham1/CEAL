"""Runs the session graph and maps the final state to the SessionResponse
contract. Optionally consults the guardrails output audit (best-effort)."""

from __future__ import annotations

import logging
import uuid
from typing import Optional

import httpx

from shared.schemas import (
    Diagnosis,
    Grounding,
    Hint,
    PracticeTwin,
    RevisionReason,
    SessionBuildRequest,
    SessionResponse,
)

from .config import settings
from .generator import ContentGenerator, LLMContentGenerator
from .graph import build_graph

log = logging.getLogger("session.builder")


class SessionBuilder:
    def __init__(self, generator: Optional[ContentGenerator] = None):
        self.generator = generator or LLMContentGenerator()
        self.graph = build_graph(self.generator)

    def build(self, req: SessionBuildRequest) -> SessionResponse:
        rid = req.request_id or str(uuid.uuid4())
        revision = req.revision
        rev_findings = []
        if revision and revision.findings:
            rev_findings = [f.model_dump() for f in revision.findings]

        init = {
            "request_id": rid,
            "raw_problem_text": req.parsed_problem.problem_text,
            "skill_in": req.parsed_problem.skill,
            "attempt": req.parsed_problem.attempt,
            "rag_chunks": [c.model_dump() for c in req.rag_context.chunks],
            "rag_score": req.rag_context.score,
            "rag_skill_hint": req.rag_context.skill,
            "revision_reason": (
                revision.reason.value if revision and revision.reason else None
            ),
            "revision_findings": rev_findings,
            "revision_of": revision.prior_session_id if revision else None,
            "revision_generation": (
                int(revision.generation) if revision else 0
            ),
            "hints_seen": revision.hints_seen if revision else None,
        }
        state = self.graph.invoke(init)

        spoil_passed = bool(state.get("spoil_check_passed", False))
        soft_repaired = bool(state.get("soft_repaired", False))
        # Best-effort authoritative gate (n8n also runs this as the final node).
        # Skip when we already soft-repaired — content is intentionally safe fallbacks.
        if (
            spoil_passed
            and not soft_repaired
            and settings.call_guardrails_output
            and settings.guardrails_url
        ):
            spoil_passed = self._guardrails_output_ok(state, rid)

        diag_state = state.get("diagnosis")
        diagnosis = (
            Diagnosis(**diag_state)
            if diag_state and diag_state.get("detected")
            else None
        )

        rev_reason = None
        if state.get("revision_reason"):
            try:
                rev_reason = RevisionReason(state["revision_reason"])
            except ValueError:
                rev_reason = None

        resp = SessionResponse(
            session_id=state.get("session_id", str(uuid.uuid4())),
            skill=state.get("skill", req.parsed_problem.skill),
            problem_text=state.get("problem_text", req.parsed_problem.problem_text),
            hints=[
                Hint(level=h["level"], text=h["text"],
                     targets_mistake=h.get("targets_mistake", False))
                for h in state.get("hints", [])
            ],
            practice_twins=[
                PracticeTwin(
                    problem_text=t["problem_text"],
                    parent_answer=t["parent_answer"],
                    difficulty=t.get("difficulty"),
                    solution_steps=list(t.get("solution_steps") or []),
                )
                for t in state.get("twins", [])
            ],
            parent_answer=state.get("parent_answer", ""),
            solution_steps=state.get("solution_steps", []),
            concept_summary=state.get("concept_summary", ""),
            diagnosis=diagnosis,
            teaching_notes=state.get("teaching_notes", ""),
            misconceptions_used=state.get("misconceptions_used", []),
            spoil_check_passed=spoil_passed,
            rag_hit=bool(state.get("rag_hit", False)),
            grounding=Grounding(state.get("grounding", "generic_fallback")),
            request_id=rid,
            revision_of=state.get("revision_of"),
            revision_reason=rev_reason,
            revision_generation=int(state.get("revision_generation") or 0),
            soft_repaired=soft_repaired,
        )
        log.info(
            "build rid=%s skill=%s grounding=%s rag_hit=%s spoil_ok=%s "
            "soft_repaired=%s rev_gen=%s hints=%d twins=%d",
            rid, resp.skill, resp.grounding.value, resp.rag_hit, resp.spoil_check_passed,
            resp.soft_repaired, resp.revision_generation,
            len(resp.hints), len(resp.practice_twins),
        )
        return resp

    def _guardrails_output_ok(self, state: dict, rid: str) -> bool:
        try:  # pragma: no cover - needs a running guardrails service
            payload = {
                "problem_text": state.get("problem_text", ""),
                "hints": [h["text"] for h in state.get("hints", [])],
                "practice_twins": [t["problem_text"] for t in state.get("twins", [])],
                "parent_answer": state.get("parent_answer", ""),
                "request_id": rid,
            }
            r = httpx.post(
                f"{settings.guardrails_url.rstrip('/')}/v1/output/check",
                json=payload, timeout=10.0,
            )
            r.raise_for_status()
            return bool(r.json().get("passed", False))
        except Exception as exc:  # pragma: no cover
            log.warning("guardrails output check unavailable (%s); using self-check", exc)
            return True  # fall back to the local self-check result
