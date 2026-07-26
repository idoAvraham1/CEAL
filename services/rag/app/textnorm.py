"""OCR / problem-text normalizer shared by the classifier and retriever.

Student problems often arrive as noisy OCR (source watermarks like
``teachoo.com``, stray symbols like ``£`` / ``%xX``, degree glyphs). Feeding
that raw text into the keyword classifier or the embedder both hurts accuracy
and — in the worst case — lets a stray ``%`` masquerade as a percentage
problem. ``clean_problem_text`` is deliberately conservative: it strips
watermarks and non-math junk and normalizes the degree symbol, but never drops
digits or real math vocabulary, and it does NOT expand ``%`` into the word
"percent" (so a stray ``%`` can't manufacture a false percentage signal — the
classifier requires a digit-adjacent ``%`` instead).
"""

from __future__ import annotations

import re

# Full URLs and bare www.* hosts.
_URL_RE = re.compile(r"https?://\S+|\bwww\.\S+", re.I)
# Source watermarks / domains (teachoo.com, feachoo.com OCR variants, etc.).
_WATERMARK_RE = re.compile(r"\b[a-z0-9][a-z0-9-]*\.(?:com|org|net|io|co|edu)\b", re.I)
# Degree glyph -> the word "degrees" so it survives as a geometry signal.
_DEGREE_RE = re.compile(r"\s*°")
# Characters we keep: alphanumerics, whitespace, and core math symbols. Anything
# else (£, ©, ¢, box-drawing OCR noise, ...) becomes a space.
_ALLOWED_RE = re.compile(r"[^0-9A-Za-z\s%=+\-*/^().,:√π×÷]")
_WS_RE = re.compile(r"\s+")


def clean_problem_text(raw: str) -> str:
    """Normalize noisy problem / OCR text for classification and embedding."""
    if not raw:
        return ""
    text = _URL_RE.sub(" ", raw)
    text = _WATERMARK_RE.sub(" ", text)
    text = _DEGREE_RE.sub(" degrees ", text)
    text = _ALLOWED_RE.sub(" ", text)
    return _WS_RE.sub(" ", text).strip()
