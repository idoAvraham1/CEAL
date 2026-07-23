"""Guardrails runtime config (env-driven, no secrets in code)."""

from __future__ import annotations

import os


class Settings:
    service_name: str = "guardrails"
    port: int = int(os.getenv("PORT", "8001"))

    # Use the LLM judge for ambiguous cases when the provider is configured.
    # Rules always run; the judge only refines uncertain verdicts.
    use_llm_judge: bool = os.getenv("USE_LLM_JUDGE", "true").lower() in {"1", "true", "yes"}

    # Below this rule-confidence the input judge is consulted (if enabled).
    input_judge_min_confidence: float = float(os.getenv("INPUT_JUDGE_MIN_CONFIDENCE", "0.6"))

    # Output audit fails closed: if the judge is enabled it must confirm a pass.
    output_fail_closed: bool = os.getenv("OUTPUT_FAIL_CLOSED", "true").lower() in {
        "1",
        "true",
        "yes",
    }


settings = Settings()
