"""Runs the session graph and maps the final state to the SessionResponse
contract. Optionally consults the guardrails output audit (best-effort).

Also exposes findings-scoped ``repair()`` so n8n can regenerate only hints
and/or twins after an output-guardrails failure — without a full rebuild.
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

import httpx

from shared.schemas import (
    Diagnosis,
    Grounding,
    Hint,
    PracticeTwin,
    RevisionFinding,
    RevisionReason,
    SessionBuildRequest,
    SessionRepairRequest,
    SessionResponse,
)

from .answer_reconcile import clean_solution_steps, reconcile_parent_answer
from .config import settings
from .generator import ContentGenerator, LLMContentGenerator
from .graph import build_graph
from .spoilcheck import format_revision_notes, self_check, soft_repair_hints

log = logging.getLogger("session.builder")


def _fallback_playbook() -> str:
    path = Path(settings.fallback_dir) / "generic_playbook.md"
    try:
        return path.read_text(encoding="utf-8")
    except OSError:  # pragma: no cover
        return "Use a general understand/plan/do hint ladder. Keep the answer parent-only."


def _grounding_context(rag_chunks: list, rag_score: float) -> Tuple[str, bool, str]:
    """Return (context_text, rag_hit, grounding_enum_value)."""
    if rag_chunks and float(rag_score or 0) >= settings.score_threshold:
        ctx = "\n\n".join(
            (c.get("text") if isinstance(c, dict) else getattr(c, "text", "")) or ""
            for c in rag_chunks[:3]
        )
        return ctx, True, "rag"
    return _fallback_playbook(), False, "generic_fallback"


def repair_scope(findings: List[RevisionFinding]) -> Tuple[bool, bool]:
    """Decide whether to regen hints and/or twins from finding locators.

    Returns (need_hints, need_twins). Defaults to hints-only when unclear.
    """
    need_hints = False
    need_twins = False
    for f in findings:
        w = (f.where or "").strip().lower()
        if w.startswith("twin"):
            need_twins = True
        elif w.startswith("hint"):
            need_hints = True
        else:
            # overall / empty / unknown → fix kid-facing coaching ladder
            need_hints = True
    if not need_hints and not need_twins:
        need_hints = True
    return need_hints, need_twins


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

    def repair(self, req: SessionRepairRequest) -> SessionResponse:
        """Regen only hints and/or twins from guardrail findings; keep the rest."""
        prior = req.prior_session
        rid = req.request_id or prior.request_id or str(uuid.uuid4())
        findings = list(req.findings or [])
        need_hints, need_twins = repair_scope(findings)
        revision_notes = format_revision_notes(
            "guardrail_failed",
            [f.model_dump() for f in findings],
        )

        chunks = [c.model_dump() for c in (req.rag_context.chunks or [])]
        grounding_context, rag_hit, grounding_val = _grounding_context(
            chunks, float(req.rag_context.score or 0),
        )
        # Prefer prior grounding flags when no fresh RAG was passed.
        if not chunks:
            rag_hit = bool(prior.rag_hit)
            grounding_val = prior.grounding.value if prior.grounding else grounding_val
            if prior.grounding == Grounding.generic_fallback:
                grounding_context = _fallback_playbook()

        misconception = ""
        if prior.diagnosis and prior.diagnosis.detected:
            misconception = prior.diagnosis.misconception or ""

        hints = [
            {"level": h.level, "text": h.text, "targets_mistake": h.targets_mistake}
            for h in prior.hints
        ]
        teaching_notes = prior.teaching_notes or ""
        misconceptions_used = list(prior.misconceptions_used or [])
        soft_repaired = False

        if need_hints:
            data = self.generator.hints(
                problem_text=prior.problem_text,
                skill=prior.skill,
                attempt=req.attempt or "",
                misconception=misconception,
                grounding_context=grounding_context,
                revision_notes=revision_notes,
            )
            raw_hints = data.get("hints", [])
            hints = []
            for i, h in enumerate(raw_hints[: settings.num_hints], start=1):
                if isinstance(h, dict):
                    hints.append({
                        "level": h.get("level", i),
                        "text": str(h.get("text", "")).strip(),
                        "targets_mistake": bool(h.get("targets_mistake", False)),
                    })
                else:
                    hints.append({
                        "level": i, "text": str(h).strip(), "targets_mistake": False,
                    })
            if misconception and hints:
                hints[0]["targets_mistake"] = True
            teaching_notes = str(data.get("teaching_notes", "")).strip() or teaching_notes
            misconceptions_used = list(
                data.get("misconceptions_used") or misconceptions_used
            )

            twin_texts = [t.problem_text for t in prior.practice_twins]
            ok, spoil_findings = self_check(
                prior.problem_text,
                [h["text"] for h in hints],
                twin_texts,
                prior.parent_answer,
            )
            if not ok:
                hints = soft_repair_hints(hints, prior.skill)
                soft_repaired = True
                log.info(
                    "repair soft-repaired hints rid=%s findings=%s",
                    rid, spoil_findings,
                )

        twins_out = [
            {
                "problem_text": t.problem_text,
                "parent_answer": t.parent_answer,
                "difficulty": t.difficulty,
                "solution_steps": list(t.solution_steps or []),
            }
            for t in prior.practice_twins
        ]
        if need_twins:
            raw_twins = self.generator.twins(
                problem_text=prior.problem_text,
                skill=prior.skill,
                grounding_context=grounding_context,
            )
            twins_out = []
            for t in raw_twins[: settings.num_twins]:
                steps = t.get("solution_steps") or []
                if not isinstance(steps, list):
                    steps = []
                steps = clean_solution_steps(
                    [str(s).strip() for s in steps if str(s).strip()]
                )
                pa = str(t.get("parent_answer", "")).strip()
                pa, _ = reconcile_parent_answer(pa, steps)
                twins_out.append({
                    "problem_text": str(t.get("problem_text", "")).strip(),
                    "parent_answer": pa,
                    "difficulty": (str(t.get("difficulty", "")).strip() or None),
                    "solution_steps": steps,
                })

        # Final local spoil check on the repaired kid-facing surface.
        ok, _ = self_check(
            prior.problem_text,
            [h["text"] for h in hints],
            [t["problem_text"] for t in twins_out],
            prior.parent_answer,
        )
        if not ok and need_hints:
            hints = soft_repair_hints(hints, prior.skill)
            soft_repaired = True
            ok = True

        resp = SessionResponse(
            session_id=str(uuid.uuid4()),
            skill=prior.skill,
            problem_text=prior.problem_text,
            hints=[
                Hint(
                    level=h["level"], text=h["text"],
                    targets_mistake=h.get("targets_mistake", False),
                )
                for h in hints
            ],
            practice_twins=[
                PracticeTwin(
                    problem_text=t["problem_text"],
                    parent_answer=t["parent_answer"],
                    difficulty=t.get("difficulty"),
                    solution_steps=list(t.get("solution_steps") or []),
                )
                for t in twins_out
            ],
            parent_answer=prior.parent_answer,
            solution_steps=list(prior.solution_steps or []),
            concept_summary=prior.concept_summary or "",
            diagnosis=prior.diagnosis,
            teaching_notes=teaching_notes,
            misconceptions_used=misconceptions_used,
            spoil_check_passed=ok,
            rag_hit=rag_hit,
            grounding=Grounding(grounding_val),
            request_id=rid,
            revision_of=prior.session_id,
            revision_reason=RevisionReason.guardrail_failed,
            revision_generation=int(req.generation or 1),
            soft_repaired=soft_repaired,
        )
        log.info(
            "repair rid=%s prior=%s need_hints=%s need_twins=%s spoil_ok=%s "
            "soft_repaired=%s gen=%s",
            rid, prior.session_id, need_hints, need_twins,
            resp.spoil_check_passed, resp.soft_repaired, resp.revision_generation,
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
