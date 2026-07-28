"""Frozen CEAL contracts shared across all four services.

These Pydantic models ARE the contract. Do not change response shapes without
bumping the OpenAPI docs in shared/openapi/ and docs/contracts.md.
"""

from .models import (  # noqa: F401
    ErrorEnvelope,
    ErrorDetail,
    # guardrails
    InputCheckRequest,
    InputCheckResponse,
    OutputCheckRequest,
    OutputCheckResponse,
    GuardrailFinding,
    # intake / vision
    ParsedProblem,
    VisionResult,
    RagChunk,
    RagContext,
    RagQueryRequest,
    RagQueryResponse,
    # session
    Hint,
    PracticeTwin,
    Diagnosis,
    RevisionReason,
    RevisionFinding,
    SessionRevision,
    SessionBuildRequest,
    SessionRepairRequest,
    SessionResponse,
    Grounding,
    SkillClassifyRequest,
    SkillClassifyResponse,
)

__all__ = [
    "ErrorEnvelope",
    "ErrorDetail",
    "InputCheckRequest",
    "InputCheckResponse",
    "OutputCheckRequest",
    "OutputCheckResponse",
    "GuardrailFinding",
    "ParsedProblem",
    "VisionResult",
    "RagChunk",
    "RagContext",
    "RagQueryRequest",
    "RagQueryResponse",
    "SkillClassifyRequest",
    "SkillClassifyResponse",
    "Hint",
    "PracticeTwin",
    "Diagnosis",
    "RevisionReason",
    "RevisionFinding",
    "SessionRevision",
    "SessionBuildRequest",
    "SessionRepairRequest",
    "SessionResponse",
    "Grounding",
]
