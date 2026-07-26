"""RAG FastAPI service (port 8003).

Endpoints:
  GET  /healthz
  POST /v1/query           — retrieve playbook/misconception/twin chunks
  POST /v1/classify-skill  — map problem text → skills.yaml key (rules + LLM)

Returns cited chunks + normalized skill + aggregate relevance score. The
rag_hit / generic_fallback decision is made downstream (n8n/session) by
comparing `score` to the threshold. Session never calls this service.
"""

from __future__ import annotations

import logging
import uuid
from typing import Callable, Optional

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from shared.schemas import (
    RagQueryRequest,
    RagQueryResponse,
    SkillClassifyRequest,
    SkillClassifyResponse,
)

from .classifier import classify_skill
from .config import settings
from .retriever import Retriever

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","svc":"rag","level":"%(levelname)s","msg":"%(message)s"}',
)
log = logging.getLogger("rag")

app = FastAPI(title="CEAL RAG", version="1.0.0")

# Build the index once at startup (corpus embedded + stored).
_retriever: Optional[Retriever] = None
# Test seam: inject a fake LLM for classify-skill without network.
_classify_llm_fn: Optional[Callable[[str, str], str]] = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever(settings)
    return _retriever


def set_classify_llm_fn(fn: Optional[Callable[[str, str], str]]) -> None:
    """Test seam for the skill classifier LLM path."""
    global _classify_llm_fn
    _classify_llm_fn = fn


@app.on_event("startup")
def _startup() -> None:
    get_retriever()


@app.get("/healthz")
def healthz() -> dict:
    r = get_retriever()
    return {"status": "ok", "service": "rag", "docs": len(r.docs)}


@app.post("/v1/query", response_model=RagQueryResponse)
def query(req: RagQueryRequest) -> RagQueryResponse:
    rid = req.request_id or str(uuid.uuid4())
    ctx = get_retriever().query(
        req.problem_text,
        req.skill,
        req.top_k,
        student_grade=req.student_grade,
        skill_confidence=req.skill_confidence,
    )
    log.info(
        "query rid=%s skill=%s -> inferred=%s score=%.3f chunks=%d",
        rid, req.skill, ctx.skill, ctx.score, len(ctx.chunks),
    )
    return RagQueryResponse(
        chunks=ctx.chunks, score=ctx.score, skill=ctx.skill, request_id=rid
    )


@app.post("/v1/classify-skill", response_model=SkillClassifyResponse)
def classify_skill_endpoint(req: SkillClassifyRequest) -> SkillClassifyResponse:
    rid = req.request_id or str(uuid.uuid4())
    result = classify_skill(req.text, llm_fn=_classify_llm_fn)
    log.info(
        "classify-skill rid=%s skill=%s conf=%.2f method=%s",
        rid, result.skill, result.confidence, result.method,
    )
    return SkillClassifyResponse(
        skill=result.skill,
        confidence=result.confidence,
        method=result.method,
        request_id=rid,
    )


@app.exception_handler(Exception)
async def _unhandled(_request, exc: Exception):  # pragma: no cover
    log.exception("unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL", "message": str(exc), "details": {}}},
    )
