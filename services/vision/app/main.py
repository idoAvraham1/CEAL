"""Vision FastAPI service (port 8002) — Route A (local OCR heuristic).

Endpoints:
  GET  /healthz
  POST /v1/classify  — printed | handwritten (OCR-signal heuristic, no model)
  POST /v1/analyse   — OCR + cleanup, PRINTED path only

The OCR provider is injectable (set_provider) so tests run without the
Tesseract binary. n8n calls classify first; only `printed` images go to analyse.
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse

from shared.schemas import VisionResult

from .analyse import clean_ocr_text
from .classifier import classify as classify_ocr
from .config import settings
from .ocr import OcrProvider, TesseractOcrProvider

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","svc":"vision","level":"%(levelname)s","msg":"%(message)s"}',
)
log = logging.getLogger("vision")

app = FastAPI(title="CEAL Vision", version="1.0.0")

_provider: Optional[OcrProvider] = None


def get_provider() -> OcrProvider:
    global _provider
    if _provider is None:
        _provider = TesseractOcrProvider(
            lang=settings.ocr_lang,
            min_word_conf=settings.ocr_min_word_conf,
            psm=settings.ocr_psm,
            auto_invert=settings.ocr_auto_invert,
            upscale_min_width=settings.ocr_upscale_min_width,
            binarize=settings.ocr_binarize,
        )
    return _provider


def set_provider(provider: OcrProvider) -> None:
    """Test seam: inject a fake OCR provider."""
    global _provider
    _provider = provider


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": settings.service_name}


@app.post("/v1/classify", response_model=VisionResult)
async def classify(file: UploadFile = File(...)) -> VisionResult:
    image_bytes = await file.read()
    ocr = get_provider().analyze(image_bytes)
    result = classify_ocr(ocr, settings)
    log.info("classify label=%s conf=%.2f words=%d meanconf=%.1f",
             result.label, result.confidence, ocr.word_count, ocr.mean_confidence)
    return VisionResult(label=result.label, confidence=result.confidence, ocr_text=None)


@app.post("/v1/analyse", response_model=VisionResult)
async def analyse(file: UploadFile = File(...)) -> VisionResult:
    image_bytes = await file.read()
    ocr = get_provider().analyze(image_bytes)
    result = classify_ocr(ocr, settings)

    # PRINTED path only: never trust OCR text from a non-printed image.
    if result.label != "printed":
        log.info("analyse refused: label=%s (no OCR text returned)", result.label)
        return VisionResult(label=result.label, confidence=result.confidence, ocr_text=None)

    cleaned = clean_ocr_text(ocr.text)
    log.info("analyse printed ok: %d chars extracted", len(cleaned))
    return VisionResult(label="printed", confidence=result.confidence, ocr_text=cleaned)


@app.exception_handler(Exception)
async def _unhandled(_request, exc: Exception):  # pragma: no cover
    log.exception("unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL", "message": str(exc), "details": {}}},
    )
