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
        init = {
            "request_id": rid,
            "raw_problem_text": req.parsed_problem.problem_text,
            "skill_in": req.parsed_problem.skill,
            "attempt": req.parsed_problem.attempt,
            "rag_chunks": [c.model_dump() for c in req.rag_context.chunks],
            "rag_score": req.rag_context.score,
            "rag_skill_hint": req.rag_context.skill,
        }
        state = self.graph.invoke(init)

        spoil_passed = bool(state.get("spoil_check_passed", False))
        # Best-effort authoritative gate (n8n also runs this as the final node).
        if spoil_passed and settings.call_guardrails_output and settings.guardrails_url:
            spoil_passed = self._guardrails_output_ok(state, rid)

        diag_state = state.get("diagnosis")
        diagnosis = (
            Diagnosis(**diag_state)
            if diag_state and diag_state.get("detected")
            else None
        )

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
                PracticeTwin(problem_text=t["problem_text"],
                             parent_answer=t["parent_answer"],
                             difficulty=t.get("difficulty"))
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
        )
        log.info(
            "build rid=%s skill=%s grounding=%s rag_hit=%s spoil_ok=%s hints=%d twins=%d",
            rid, resp.skill, resp.grounding.value, resp.rag_hit, resp.spoil_check_passed,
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
