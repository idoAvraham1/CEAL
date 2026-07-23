"""Session FastAPI service (port 8004) — the product brain.

Endpoints:
  GET  /healthz
  POST /v1/build  — build a full learning session from parsed_problem +
                    rag_context (+ optional vision_result). NEVER calls RAG.

The builder/generator is lazily constructed so importing this module (e.g. in
tests) needs no API key. Tests inject a FakeContentGenerator via set_builder().
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from shared.schemas import SessionBuildRequest, SessionResponse

from .builder import SessionBuilder

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","svc":"session","level":"%(levelname)s","msg":"%(message)s"}',
)
log = logging.getLogger("session")

app = FastAPI(title="CEAL Session", version="1.0.0")

_builder: Optional[SessionBuilder] = None


def get_builder() -> SessionBuilder:
    global _builder
    if _builder is None:
        _builder = SessionBuilder()  # default LLM generator (needs env at call time)
    return _builder


def set_builder(builder: SessionBuilder) -> None:
    """Test seam: inject a builder wired with a FakeContentGenerator."""
    global _builder
    _builder = builder


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "session"}


@app.post("/v1/build", response_model=SessionResponse)
def build(req: SessionBuildRequest) -> SessionResponse:
    return get_builder().build(req)


@app.exception_handler(Exception)
async def _unhandled(_request, exc: Exception):  # pragma: no cover
    log.exception("unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL", "message": str(exc), "details": {}}},
    )
