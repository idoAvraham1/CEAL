"""The CEAL session LangGraph.

Nodes (see docs/langgraph.md):
  normalize_problem -> resolve_skill -> select_grounding
  -> generate_parent_answer -> [verify_answer?] -> diagnose_attempt
  -> generate_hints -> generate_twins -> [verify_twins?]
  -> anti_spoil_self_check --(regen once if leak)--> generate_hints
                            --(ok)--> package_session

This service NEVER calls RAG. It only uses the rag_context passed in. All LLM
work goes through the injected ContentGenerator (shared/llm.py under the hood).
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, TypedDict

from langgraph.graph import END, StateGraph

from shared.skills import UNKNOWN_SKILL, normalize_skill

from .answer_reconcile import clean_solution_steps, reconcile_parent_answer
from .config import settings
from .generator import ContentGenerator
from .spoilcheck import format_revision_notes, self_check, soft_repair_hints

log = logging.getLogger("session.graph")


class SessionState(TypedDict, total=False):
    request_id: str
    session_id: str
    # inputs
    raw_problem_text: str
    skill_in: str
    attempt: Optional[str]
    rag_chunks: List[Dict[str, Any]]
    rag_score: float
    rag_skill_hint: Optional[str]
    # optional rebuild context (from SessionBuildRequest.revision)
    revision_reason: Optional[str]
    revision_findings: List[Dict[str, Any]]
    revision_of: Optional[str]
    revision_generation: int
    hints_seen: Optional[int]
    # derived
    problem_text: str
    skill: str
    grounding: str
    rag_hit: bool
    grounding_context: str
    # generated
    parent_answer: str
    solution_steps: List[str]
    concept_summary: str
    diagnosis: Dict[str, Any]
    hints: List[Dict[str, Any]]
    teaching_notes: str
    misconceptions_used: List[str]
    twins: List[Dict[str, Any]]
    # control
    spoil_check_passed: bool
    spoil_findings: List[str]
    regen_count: int
    soft_repaired: bool


def _fallback_playbook() -> str:
    path = Path(settings.fallback_dir) / "generic_playbook.md"
    try:
        return path.read_text(encoding="utf-8")
    except OSError:  # pragma: no cover
        return "Use a general understand/plan/do hint ladder. Keep the answer parent-only."


def _revision_notes_for_hints(state: SessionState) -> str:
    """Prefer live spoil findings (regen), else inbound SessionRevision findings."""
    spoil = state.get("spoil_findings") or []
    if spoil and state.get("regen_count", 0) > 0:
        return format_revision_notes("guardrail_failed", spoil)
    reason = state.get("revision_reason")
    findings = state.get("revision_findings") or []
    if reason or findings:
        return format_revision_notes(reason, findings)
    return "(none)"


def build_graph(generator: ContentGenerator):
    """Compile the session graph bound to a specific content generator."""

    def normalize_problem(state: SessionState) -> SessionState:
        text = " ".join((state.get("raw_problem_text") or "").split())
        return {
            "problem_text": text,
            "regen_count": 0,
            "soft_repaired": False,
            "session_id": str(uuid.uuid4()),
        }

    def resolve_skill(state: SessionState) -> SessionState:
        skill = normalize_skill(state.get("skill_in"))
        if skill == UNKNOWN_SKILL and state.get("rag_skill_hint"):
            skill = normalize_skill(state["rag_skill_hint"])
        return {"skill": skill}

    def select_grounding(state: SessionState) -> SessionState:
        chunks = state.get("rag_chunks") or []
        score = float(state.get("rag_score") or 0.0)
        if chunks and score >= settings.score_threshold:
            # Use up to 3 chunks (playbook + misconception + twin template).
            ctx = "\n\n".join(c.get("text", "") for c in chunks[:3])
            return {"grounding": "rag", "rag_hit": True, "grounding_context": ctx}
        return {"grounding": "generic_fallback", "rag_hit": False,
                "grounding_context": _fallback_playbook()}

    def generate_parent_answer(state: SessionState) -> SessionState:
        data = generator.parent_answer(
            problem_text=state["problem_text"], skill=state["skill"],
            grounding_context=state["grounding_context"],
        )
        steps = clean_solution_steps(list(data.get("solution_steps", [])))
        pa = str(data.get("parent_answer", "")).strip()
        pa, corrected = reconcile_parent_answer(pa, steps)
        if corrected:
            log.info(
                "reconcile parent_answer from solution_steps: -> %r", pa,
            )
        return {"parent_answer": pa,
                "solution_steps": steps,
                "concept_summary": str(data.get("concept_summary", "")).strip()}

    def verify_answer(state: SessionState) -> SessionState:
        data = generator.verify(
            problem_text=state["problem_text"], skill=state["skill"],
            parent_answer=state.get("parent_answer", ""),
            solution_steps=state.get("solution_steps", []),
        )
        pa = str(data.get("parent_answer", "")).strip() or state.get("parent_answer", "")
        steps = clean_solution_steps(
            list(data.get("solution_steps", [])) or state.get("solution_steps", [])
        )
        if pa != state.get("parent_answer", ""):
            log.info("verify_answer corrected parent answer: %r -> %r",
                     state.get("parent_answer"), pa)
        pa, corrected = reconcile_parent_answer(pa, steps)
        if corrected:
            log.info(
                "reconcile after verify_answer: parent_answer -> %r", pa,
            )
        return {"parent_answer": pa, "solution_steps": steps}

    def diagnose_attempt(state: SessionState) -> SessionState:
        attempt = (state.get("attempt") or "").strip()
        if not attempt:
            return {"diagnosis": {"detected": False, "misconception": "",
                                  "addressed_in_hint": 1}}
        data = generator.diagnose(
            problem_text=state["problem_text"], skill=state["skill"],
            attempt=attempt, grounding_context=state["grounding_context"],
        )
        return {"diagnosis": {
            "detected": bool(data.get("detected", False)),
            "misconception": str(data.get("misconception", "")).strip(),
            "addressed_in_hint": 1,
        }}

    def generate_hints(state: SessionState) -> SessionState:
        diag = state.get("diagnosis") or {}
        misconception = diag.get("misconception", "") if diag.get("detected") else ""
        revision_notes = _revision_notes_for_hints(state)
        data = generator.hints(
            problem_text=state["problem_text"], skill=state["skill"],
            attempt=state.get("attempt") or "", misconception=misconception,
            grounding_context=state["grounding_context"],
            revision_notes=revision_notes,
        )
        hints = data.get("hints", [])
        # normalize to {level, text, targets_mistake} and cap to configured count
        norm = []
        for i, h in enumerate(hints[: settings.num_hints], start=1):
            if isinstance(h, dict):
                norm.append({"level": h.get("level", i),
                             "text": str(h.get("text", "")).strip(),
                             "targets_mistake": bool(h.get("targets_mistake", False))})
            else:
                norm.append({"level": i, "text": str(h).strip(),
                             "targets_mistake": False})
        # Diagnosed mistake or user_stuck revision → flag hint 1.
        if (misconception or (
            state.get("revision_reason") == "user_stuck"
            and (state.get("revision_findings") or [])
        )) and norm:
            norm[0]["targets_mistake"] = True
        return {"hints": norm,
                "teaching_notes": str(data.get("teaching_notes", "")).strip(),
                "misconceptions_used": list(data.get("misconceptions_used", []))}

    def generate_twins(state: SessionState) -> SessionState:
        twins = generator.twins(
            problem_text=state["problem_text"], skill=state["skill"],
            grounding_context=state["grounding_context"],
        )
        norm = []
        for i, t in enumerate(twins[: settings.num_twins]):
            steps = t.get("solution_steps") or []
            if not isinstance(steps, list):
                steps = []
            steps = clean_solution_steps(
                [str(s).strip() for s in steps if str(s).strip()]
            )
            pa = str(t.get("parent_answer", "")).strip()
            pa, corrected = reconcile_parent_answer(pa, steps)
            if corrected:
                log.info(
                    "reconcile twins[%d] parent_answer from steps: -> %r", i, pa,
                )
            norm.append({
                "problem_text": str(t.get("problem_text", "")).strip(),
                "parent_answer": pa,
                "difficulty": (str(t.get("difficulty", "")).strip() or None),
                "solution_steps": steps,
            })
        return {"twins": norm}

    def verify_twins(state: SessionState) -> SessionState:
        """Same verify() path as the main problem, once per twin."""
        skill = state.get("skill") or UNKNOWN_SKILL
        out = []
        for i, t in enumerate(state.get("twins") or []):
            problem = (t.get("problem_text") or "").strip()
            if not problem:
                out.append(t)
                continue
            proposed = str(t.get("parent_answer", "")).strip()
            proposed_steps = list(t.get("solution_steps") or [])
            data = generator.verify(
                problem_text=problem,
                skill=skill,
                parent_answer=proposed,
                solution_steps=proposed_steps,
            )
            pa = str(data.get("parent_answer", "")).strip() or proposed
            steps = clean_solution_steps(
                list(data.get("solution_steps", [])) or proposed_steps
            )
            if pa != proposed:
                log.info(
                    "verify_twins[%d] corrected parent answer: %r -> %r",
                    i, proposed, pa,
                )
            pa, corrected = reconcile_parent_answer(pa, steps)
            if corrected:
                log.info(
                    "reconcile after verify_twins[%d]: parent_answer -> %r",
                    i, pa,
                )
            out.append({
                **t,
                "parent_answer": pa,
                "solution_steps": steps,
            })
        return {"twins": out}

    def anti_spoil_self_check(state: SessionState) -> SessionState:
        hint_texts = [h["text"] for h in state.get("hints", [])]
        twin_texts = [t["problem_text"] for t in state.get("twins", [])]
        # The diagnosis misconception is kid-facing, so audit it too.
        diag = state.get("diagnosis") or {}
        if diag.get("detected") and diag.get("misconception"):
            hint_texts = hint_texts + [diag["misconception"]]
        passed, findings = self_check(
            state["problem_text"], hint_texts, twin_texts, state.get("parent_answer", "")
        )
        return {"spoil_check_passed": passed, "spoil_findings": findings}

    def route_after_check(state: SessionState) -> str:
        if state.get("spoil_check_passed"):
            return "done"
        if state.get("regen_count", 0) < settings.max_regens:
            return "regen"
        return "soft_repair"

    def bump_regen(state: SessionState) -> SessionState:
        log.info("regenerating hints after spoiler: %s", state.get("spoil_findings"))
        return {"regen_count": state.get("regen_count", 0) + 1}

    def apply_soft_repair(state: SessionState) -> SessionState:
        skill = state.get("skill") or "unknown"
        hints = soft_repair_hints(state.get("hints") or [], skill)
        diag = dict(state.get("diagnosis") or {})
        # Clear kid-facing diagnosis text if it might still spoil.
        if diag.get("detected") and diag.get("misconception"):
            _, diag_findings = self_check(
                state["problem_text"],
                [diag["misconception"]],
                [],
                state.get("parent_answer", ""),
            )
            if diag_findings:
                diag = {"detected": False, "misconception": "", "addressed_in_hint": 1}
        log.info("soft-repaired hints after persistent spoiler: %s",
                 state.get("spoil_findings"))
        return {
            "hints": hints,
            "diagnosis": diag,
            "soft_repaired": True,
            "spoil_check_passed": False,
        }

    def package_session(state: SessionState) -> SessionState:
        # Terminal node; the builder reads the final state. LangGraph requires a
        # node to write at least one channel, so echo the session id.
        return {"session_id": state.get("session_id", str(uuid.uuid4()))}

    g = StateGraph(SessionState)
    g.add_node("normalize_problem", normalize_problem)
    g.add_node("resolve_skill", resolve_skill)
    g.add_node("select_grounding", select_grounding)
    g.add_node("generate_parent_answer", generate_parent_answer)
    if settings.verify_answer:
        g.add_node("verify_answer", verify_answer)
        g.add_node("verify_twins", verify_twins)
    g.add_node("diagnose_attempt", diagnose_attempt)
    g.add_node("generate_hints", generate_hints)
    g.add_node("generate_twins", generate_twins)
    g.add_node("anti_spoil_self_check", anti_spoil_self_check)
    g.add_node("bump_regen", bump_regen)
    g.add_node("apply_soft_repair", apply_soft_repair)
    g.add_node("package_session", package_session)

    g.set_entry_point("normalize_problem")
    g.add_edge("normalize_problem", "resolve_skill")
    g.add_edge("resolve_skill", "select_grounding")
    g.add_edge("select_grounding", "generate_parent_answer")
    if settings.verify_answer:
        g.add_edge("generate_parent_answer", "verify_answer")
        g.add_edge("verify_answer", "diagnose_attempt")
    else:
        g.add_edge("generate_parent_answer", "diagnose_attempt")
    g.add_edge("diagnose_attempt", "generate_hints")
    g.add_edge("generate_hints", "generate_twins")
    if settings.verify_answer:
        g.add_edge("generate_twins", "verify_twins")
        g.add_edge("verify_twins", "anti_spoil_self_check")
    else:
        g.add_edge("generate_twins", "anti_spoil_self_check")
    g.add_conditional_edges(
        "anti_spoil_self_check", route_after_check,
        {"regen": "bump_regen", "done": "package_session",
         "soft_repair": "apply_soft_repair"},
    )
    g.add_edge("bump_regen", "generate_hints")
    g.add_edge("apply_soft_repair", "package_session")
    g.add_edge("package_session", END)
    return g.compile()
