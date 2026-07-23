"""Printed-vs-handwritten classifier — Route A (OCR-signal heuristic, no model).

Rationale: clean PRINTED text OCRs with high mean confidence and mostly
recognizable alphanumeric characters; HANDWRITTEN (or unreadable) images make
Tesseract's confidence collapse and yield little coherent text. We threshold on
that signal. `not_math` is intentionally omitted (see docs/vision.md): a photo
of a cat and a page of handwriting both produce weak OCR, so the heuristic can't
separate them reliably — off-topic images are caught later by guardrails on the
OCR'd text.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import Settings
from .ocr import OcrResult


@dataclass
class Classification:
    label: str          # "printed" | "handwritten"
    confidence: float   # 0-1


def classify(ocr: OcrResult, settings: Settings) -> Classification:
    printed = (
        ocr.mean_confidence >= settings.conf_threshold
        and ocr.word_count >= settings.min_words
        and ocr.alnum_ratio >= settings.min_alnum_ratio
    )
    if printed:
        # scale mean confidence (>= threshold..100) into ~0.5..1.0
        span = max(100.0 - settings.conf_threshold, 1.0)
        confidence = 0.5 + 0.5 * min((ocr.mean_confidence - settings.conf_threshold) / span, 1.0)
        return Classification(label="printed", confidence=round(confidence, 3))

    # Confidence that it's NOT clean printed text -> handwritten bucket.
    confidence = 1.0 - min(ocr.mean_confidence / max(settings.conf_threshold, 1.0), 1.0) * 0.5
    return Classification(label="handwritten", confidence=round(confidence, 3))
