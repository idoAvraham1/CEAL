"""Single LLM provider factory — OpenRouter-first, OpenAI-compatible.

NO LangGraph node or LLM judge may import a vendor SDK directly. Everything
goes through ``get_chat_model()`` / ``get_judge_model()`` so switching provider
is an ``.env`` change only.

Env (set only what the service needs):
    MODEL_PROVIDER    openrouter | openai         (informational)
    MODEL_NAME        generation (session / Ragas) — required by get_chat_model
    JUDGE_MODEL_NAME  judges / classify — required by get_judge_model
                      (falls back to MODEL_NAME if unset)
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


def _judge_model_name() -> str:
    """Judge/classify model: JUDGE_MODEL_NAME, else MODEL_NAME."""
    name = (os.getenv("JUDGE_MODEL_NAME") or os.getenv("MODEL_NAME") or "").strip()
    if not name:
        raise LLMConfigError(
            "Missing JUDGE_MODEL_NAME (or MODEL_NAME fallback). "
            "Set it in the service .env (see .env.example)."
        )
    return name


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
    """Deterministic judge / classify model (guardrails, RAG skill classify)."""
    from langchain_openai import ChatOpenAI  # lazy import

    return ChatOpenAI(
        model=_judge_model_name(),
        api_key=_require("OPENAI_API_KEY"),
        base_url=_base_url(),
        temperature=temperature,
        **kwargs,
    )


def llm_configured() -> bool:
    """True when an API key and at least one model name are set."""
    has_model = bool(
        (os.getenv("JUDGE_MODEL_NAME") or "").strip()
        or (os.getenv("MODEL_NAME") or "").strip()
    )
    return bool(os.getenv("OPENAI_API_KEY") and has_model)
