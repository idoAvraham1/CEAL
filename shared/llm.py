"""Single LLM provider factory — OpenRouter-first, OpenAI-compatible.

NO LangGraph node or LLM judge may import a vendor SDK directly. Everything
goes through ``get_chat_model()`` / ``get_judge_model()`` so switching provider
is an ``.env`` change only.

Env (V1 default = OpenRouter):
    MODEL_PROVIDER    openrouter | openai         (informational)
    MODEL_NAME        e.g. meta-llama/llama-3.1-8b-instruct
    JUDGE_MODEL_NAME  optional; defaults to MODEL_NAME
    OPENAI_API_KEY    provider key
    OPENAI_BASE_URL   https://openrouter.ai/api/v1 for OpenRouter; unset for OpenAI

We import ``langchain_openai`` lazily so that lightweight services (guardrails
rule engine, skills loader) can import ``shared`` without the LLM stack
installed.
"""

from __future__ import annotations

import os
from typing import Any, Optional


class LLMConfigError(RuntimeError):
    """Raised when required LLM env vars are missing."""


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise LLMConfigError(
            f"Missing required env var {name!r}. "
            "Set it in the service .env (see .env.example)."
        )
    return value


def _base_url() -> Optional[str]:
    # Empty string -> None so the OpenAI SDK uses its default endpoint.
    url = os.getenv("OPENAI_BASE_URL")
    return url or None


def get_chat_model(*, temperature: float = 0.2, **kwargs: Any):
    """Generation model (hints, twins, parent answer)."""
    from langchain_openai import ChatOpenAI  # lazy import

    return ChatOpenAI(
        model=_require("MODEL_NAME"),
        api_key=_require("OPENAI_API_KEY"),
        base_url=_base_url(),
        temperature=temperature,
        **kwargs,
    )


def get_judge_model(*, temperature: float = 0.0, **kwargs: Any):
    """Deterministic judge model (guardrails LLM judge, anti-spoil check)."""
    from langchain_openai import ChatOpenAI  # lazy import

    return ChatOpenAI(
        model=os.getenv("JUDGE_MODEL_NAME") or _require("MODEL_NAME"),
        api_key=_require("OPENAI_API_KEY"),
        base_url=_base_url(),
        temperature=temperature,
        **kwargs,
    )


def llm_configured() -> bool:
    """True when generation env vars are present (used to gate LLM judge)."""
    return bool(os.getenv("MODEL_NAME") and os.getenv("OPENAI_API_KEY"))
