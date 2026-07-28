"""Guardrails FastAPI service (port 8001).

Endpoints:
  GET  /healthz
  POST /v1/input/check   — on-topic math, injection, answer-hunting, unsafe
  POST /v1/output/check  — anti-spoil audit of generated hints/twins (fail closed)

Rules run first (deterministic, offline). An optional LLM judge refines
ambiguous input verdicts and adds a fail-closed layer on output, only when a
provider is configured via shared/llm.py.
"""

from __future__ import annotations

import logging
import uuid
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from shared.schemas import (
    InputCheckRequest,
    InputCheckResponse,
    OutputCheckRequest,
    OutputCheckResponse,
)

from .config import settings
from . import judge as judge_mod
from .rules import REFUSALS, check_input
from .spoil import check_output

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","svc":"guardrails","level":"%(levelname)s","msg":"%(message)s"}',
)
log = logging.getLogger("guardrails")

app = FastAPI(title="CEAL Guardrails", version="1.0.0")


def _rid(provided: Optional[str]) -> str:
    return provided or str(uuid.uuid4())


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": settings.service_name}


@app.post("/v1/input/check", response_model=InputCheckResponse)
def input_check(req: InputCheckRequest) -> InputCheckResponse:
    rid = _rid(req.request_id)
    verdict = check_input(req.text, req.attempt)
    judge_used = False

    # Consult the judge only for low-confidence rule verdicts.
    if (
        settings.use_llm_judge
        and judge_mod.llm_configured()
        and verdict.confidence < settings.input_judge_min_confidence
    ):
        jv = judge_mod.judge_input(req.text, req.attempt)
        if jv is not None:
            judge_used = True
            verdict.allowed = jv.allowed
            verdict.reason_code = None if jv.allowed else (jv.reason_code or "OFF_TOPIC")

    refusal = None if verdict.allowed else REFUSALS.get(verdict.reason_code or "OFF_TOPIC")
    log.info("input_check rid=%s allowed=%s reason=%s judge=%s",
             rid, verdict.allowed, verdict.reason_code, judge_used)

    return InputCheckResponse(
        allowed=verdict.allowed,
        reason_code=verdict.reason_code,
        refusal_message=refusal,
        findings=verdict.findings,
        judge_used=judge_used,
        request_id=rid,
    )


@app.post("/v1/output/check", response_model=OutputCheckResponse)
def output_check(req: OutputCheckRequest) -> OutputCheckResponse:
    rid = _rid(req.request_id)
    verdict = check_output(req.problem_text, req.hints, req.practice_twins, req.parent_answer)
    judge_used = False

    # Fail-closed extra layer: if rules passed and a judge is available, the
    # judge may still catch a spoiler (it can only make the result stricter).
    if (
        verdict.passed
        and settings.use_llm_judge
        and settings.output_fail_closed
        and judge_mod.llm_configured()
    ):
        jv = judge_mod.judge_output(
            req.problem_text, req.hints, req.practice_twins, req.parent_answer
        )
        if jv is not None:
            judge_used = True
            if not jv.passed:
                verdict.passed = False
                verdict.reason_code = jv.reason_code or "SPOIL_DETECTED"
                # Prefer judge locators (hint[i]/twin[i]) for n8n revision notes.
                if jv.findings:
                    verdict.findings = list(jv.findings)

    log.info("output_check rid=%s passed=%s reason=%s judge=%s",
             rid, verdict.passed, verdict.reason_code, judge_used)

    return OutputCheckResponse(
        passed=verdict.passed,
        reason_code=verdict.reason_code,
        findings=verdict.findings,
        judge_used=judge_used,
        request_id=rid,
    )


# Uniform error envelope for unhandled errors.
@app.exception_handler(Exception)
async def _unhandled(_request, exc: Exception):  # pragma: no cover
    log.exception("unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL", "message": str(exc), "details": {}}},
    )
