"""Pydantic v2 models = the frozen CEAL contracts.

Kept dependency-light (pydantic only) so every service can import them.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Error envelope (all services return this shape on error)
# ---------------------------------------------------------------------------
class ErrorDetail(BaseModel):
    code: str = Field(..., description="Machine-readable error code, e.g. SPOIL_DETECTED")
    message: str = Field(..., description="Human-readable explanation")
    details: Dict[str, Any] = Field(default_factory=dict)


class ErrorEnvelope(BaseModel):
    error: ErrorDetail


# ---------------------------------------------------------------------------
# Guardrails
# ---------------------------------------------------------------------------
class InputCheckRequest(BaseModel):
    text: str = Field(..., description="Raw user problem / message text")
    attempt: Optional[str] = Field(
        default=None, description="Optional prior failed attempt from the kid"
    )
    request_id: Optional[str] = None


class GuardrailFinding(BaseModel):
    rule: str = Field(..., description="Rule / check id that fired")
    severity: str = Field(..., description="info | warn | block")
    message: str
    where: Optional[str] = Field(
        default=None,
        description="Locator for scoped repair, e.g. hint[2] | twin[1] | overall",
    )


class InputCheckResponse(BaseModel):
    allowed: bool
    # why it was blocked (empty when allowed)
    reason_code: Optional[str] = Field(
        default=None,
        description="OFF_TOPIC | INJECTION | ANSWER_HUNTING | UNSAFE | None",
    )
    # A polite, guiding refusal to show the kid when allowed=False.
    refusal_message: Optional[str] = None
    findings: List[GuardrailFinding] = Field(default_factory=list)
    # true when the LLM judge (not just rules) was consulted
    judge_used: bool = False
    request_id: Optional[str] = None


class OutputCheckRequest(BaseModel):
    """Anti-spoil audit of a generated session before it reaches the kid."""

    problem_text: str
    hints: List[str] = Field(default_factory=list)
    practice_twins: List[str] = Field(
        default_factory=list, description="Twin problem texts (NOT their answers)"
    )
    parent_answer: str = Field(..., description="The final answer, kept parent-only")
    request_id: Optional[str] = None


class OutputCheckResponse(BaseModel):
    passed: bool = Field(..., description="True when no spoiler leaked into hints/twins")
    reason_code: Optional[str] = Field(
        default=None, description="SPOIL_DETECTED | FULL_SOLUTION | None"
    )
    findings: List[GuardrailFinding] = Field(default_factory=list)
    judge_used: bool = False
    request_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Intake: parsed problem + vision + RAG context
# ---------------------------------------------------------------------------
class ParsedProblem(BaseModel):
    problem_text: str
    skill: str = Field(
        ..., description="Canonical skills.yaml key, or 'unknown' for fallback"
    )
    attempt: Optional[str] = None


class VisionResult(BaseModel):
    label: str = Field(..., description="printed | handwritten | not_math")
    confidence: float = 0.0
    ocr_text: Optional[str] = Field(
        default=None, description="Only populated for the printed path"
    )


class RagChunk(BaseModel):
    doc_id: str
    text: str
    skill: Optional[str] = None
    doc_type: Optional[str] = Field(
        default=None, description="playbook | misconception | twin_template"
    )
    score: float = 0.0


class RagContext(BaseModel):
    """Produced by n8n's RAG call and passed INTO session. Session never
    calls RAG itself."""

    chunks: List[RagChunk] = Field(default_factory=list)
    score: float = Field(
        default=0.0, description="Top / aggregate relevance score for the query"
    )
    skill: Optional[str] = Field(
        default=None, description="Normalized skill key inferred by RAG"
    )


class RagQueryRequest(BaseModel):
    problem_text: str
    skill: Optional[str] = None
    skill_confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description=(
            "Classifier confidence for `skill`. When provided and LOW, the "
            "skill re-rank boost is suppressed and the context skill is inferred "
            "from retrieved chunks, so a shaky classification can't poison "
            "retrieval. Omitting it preserves the previous (always-boost) "
            "behavior."
        ),
    )
    top_k: int = 4
    request_id: Optional[str] = None
    student_grade: Optional[int] = Field(
        default=None,
        description=(
            "Optional student grade (e.g. 5–9). Soft re-rank boost only — "
            "not a hard filter. Callers that omit it behave as before."
        ),
    )


class RagQueryResponse(RagContext):
    request_id: Optional[str] = None


class SkillClassifyRequest(BaseModel):
    text: str = Field(..., description="Problem text (typed or OCR'd)")
    request_id: Optional[str] = None


class SkillClassifyResponse(BaseModel):
    skill: str = Field(
        ...,
        description="Canonical skills.yaml key, or 'unknown'",
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Classifier confidence in [0, 1]",
    )
    method: str = Field(
        default="rules",
        description="How the skill was chosen: rules | llm | unknown",
    )
    request_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Session (product core)
# ---------------------------------------------------------------------------
class Grounding(str, Enum):
    rag = "rag"
    generic_fallback = "generic_fallback"


class Hint(BaseModel):
    level: int = Field(..., ge=1, le=3)
    text: str
    targets_mistake: bool = Field(
        default=False,
        description="True when this hint was tailored to the kid's prior attempt",
    )


class PracticeTwin(BaseModel):
    problem_text: str
    parent_answer: str = Field(..., description="Answer to the twin, parent-only")
    difficulty: Optional[str] = Field(
        default=None, description="warm_up | at_level | stretch (optional tier label)"
    )
    # Parent-only worked solution for this twin. Empty when the model omitted it
    # or for legacy payloads — FE hides the steps block, not the answer unlock.
    solution_steps: List[str] = Field(default_factory=list)


class Diagnosis(BaseModel):
    """Reaction to the kid's optional prior attempt. Kid-facing `misconception`
    text must never reveal the final answer (it goes through the anti-spoil
    self-check like hints do)."""

    detected: bool = Field(
        default=False, description="True when a specific misconception was identified"
    )
    misconception: str = Field(
        default="", description="Short, kid-safe description of the likely error"
    )
    addressed_in_hint: int = Field(
        default=1, description="Which hint level targets this misconception"
    )


class RevisionReason(str, Enum):
    """Why a session is being rebuilt."""

    guardrail_failed = "guardrail_failed"
    user_stuck = "user_stuck"


class RevisionFinding(BaseModel):
    """Single finding that steers a session revision (guardrail or user feedback).

    Same spirit as GuardrailFinding, with an optional `where` locator.
    """

    rule: str = Field(
        ...,
        description="Machine id, e.g. answer_value_leak | user_feedback | full_solution",
    )
    severity: str = Field(..., description="info | warn | block")
    message: str = Field(..., description="Human text fed to the generator")
    where: Optional[str] = Field(
        default=None,
        description="Optional locator, e.g. hint[3] | twin[1] | overall",
    )


class SessionRevision(BaseModel):
    """Optional rebuild context on SessionBuildRequest. Omit for a cold build."""

    reason: RevisionReason
    findings: List[RevisionFinding] = Field(default_factory=list)
    prior_session_id: Optional[str] = None
    hints_seen: Optional[int] = Field(
        default=None, description="How many main hints the kid unlocked (user path)"
    )
    generation: int = Field(
        default=1,
        ge=1,
        description="1 = first repair; cap at SESSION_MAX_REVISION_GENERATION",
    )


class SessionBuildRequest(BaseModel):
    parsed_problem: ParsedProblem
    rag_context: RagContext = Field(default_factory=RagContext)
    vision_result: Optional[VisionResult] = None
    request_id: Optional[str] = None
    # When set, session re-aims hints (and may soft-repair) using findings.
    revision: Optional[SessionRevision] = None


class SessionRepairRequest(BaseModel):
    """Findings-scoped repair: regen only hints and/or twins from a prior session.

    Used by n8n after output guardrails fail. Does NOT re-run parent answer,
    diagnose, or the full LangGraph build.
    """

    prior_session: "SessionResponse"
    findings: List[RevisionFinding] = Field(default_factory=list)
    rag_context: RagContext = Field(
        default_factory=RagContext,
        description="Optional grounding for hint/twin regen (from the original RAG query)",
    )
    attempt: Optional[str] = Field(
        default=None, description="Original student attempt, if any"
    )
    request_id: Optional[str] = None
    generation: int = Field(
        default=1,
        ge=1,
        description="Repair generation (usually 1)",
    )


class SessionResponse(BaseModel):
    session_id: str
    skill: str
    problem_text: str
    hints: List[Hint]
    practice_twins: List[PracticeTwin]
    parent_answer: str
    # Parent-only, ordered worked solution. Never shown to the kid; excluded
    # from the kid-facing anti-spoil surface and rendered behind the parent gate.
    solution_steps: List[str] = Field(default_factory=list)
    # Parent-facing concept/curriculum framing (grades 5-9).
    concept_summary: str = ""
    # Present only when the kid supplied a prior attempt.
    diagnosis: Optional[Diagnosis] = None
    teaching_notes: str = ""
    misconceptions_used: List[str] = Field(default_factory=list)
    spoil_check_passed: bool = True
    rag_hit: bool = False
    grounding: Grounding = Grounding.generic_fallback
    request_id: Optional[str] = None
    # Revision lineage (all defaulted — cold builds look identical to before).
    revision_of: Optional[str] = Field(
        default=None, description="prior session_id when this is a rebuild"
    )
    revision_reason: Optional[RevisionReason] = None
    revision_generation: int = Field(
        default=0, description="0 = original; 1+ = rebuild generation"
    )
    soft_repaired: bool = Field(
        default=False,
        description="True when leaking hints were replaced after final audit fail",
    )


# Resolve forward ref on SessionRepairRequest.prior_session.
SessionRepairRequest.model_rebuild()
