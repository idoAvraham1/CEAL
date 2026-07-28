"""Session runtime config (env-driven)."""

from __future__ import annotations

import os
from pathlib import Path


class Settings:
    service_name: str = "session"
    port: int = int(os.getenv("PORT", "8004"))

    # rag_context.score below this => generic_fallback grounding.
    score_threshold: float = float(os.getenv("RAG_SCORE_THRESHOLD", "0.30"))

    # The ONLY service session may call: guardrails output anti-spoil audit.
    # Optional/best-effort; the authoritative output gate is the n8n node.
    guardrails_url: str = os.getenv("GUARDRAILS_URL", "")
    call_guardrails_output: bool = os.getenv("CALL_GUARDRAILS_OUTPUT", "false").lower() in {
        "1", "true", "yes",
    }

    # How many hint levels + practice twins to produce.
    num_hints: int = int(os.getenv("SESSION_NUM_HINTS", "3"))
    num_twins: int = int(os.getenv("SESSION_NUM_TWINS", "2"))

    # Independently re-derive & self-correct parent answers (extra LLM calls):
    # main problem once, plus once per practice twin. Same verify.txt path.
    # The heavy session path is deliberately allowed to be expensive.
    verify_answer: bool = os.getenv("SESSION_VERIFY_ANSWER", "true").lower() in {
        "1", "true", "yes", "on",
    }

    # Regenerate hints at most this many times if the self-check finds a spoiler.
    max_regens: int = int(os.getenv("SESSION_MAX_REGENS", "1"))

    # Cap for external revision generation (n8n / Still stuck). Aligns with
    # product: 1 auto guardrail repair + 1 user_stuck.
    max_revision_generation: int = int(
        os.getenv("SESSION_MAX_REVISION_GENERATION", "2")
    )

    prompts_dir: str = os.getenv(
        "PROMPTS_DIR", str(Path(__file__).resolve().parents[1] / "prompts")
    )
    fallback_dir: str = os.getenv(
        "FALLBACK_DIR", str(Path(__file__).resolve().parents[1] / "fallback")
    )


settings = Settings()
