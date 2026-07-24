"""Vision runtime config (env-driven). Route A: OCR heuristic."""

from __future__ import annotations

import os


def _flag(name: str, default: str = "true") -> bool:
    return os.getenv(name, default).lower() in {"1", "true", "yes", "on"}


class Settings:
    service_name: str = "vision"
    port: int = int(os.getenv("PORT", "8002"))

    ocr_lang: str = os.getenv("OCR_LANG", "eng")
    # Tesseract page-segmentation mode. 6 = "assume a single uniform block of
    # text" — far better than the default 3 (full-page auto) for a photo of a
    # single equation/worksheet line.
    ocr_psm: str = os.getenv("OCR_PSM", "6")
    # Keep low-confidence tokens: math glyphs OCR with lower confidence than
    # prose, and dropping them made clean printed math look unreadable.
    ocr_min_word_conf: float = float(os.getenv("OCR_MIN_WORD_CONF", "0"))

    # --- preprocessing (the fix for "printed photo -> handwritten") ----------
    # Invert when the image is light-on-dark (Tesseract expects dark-on-light).
    ocr_auto_invert: bool = _flag("OCR_AUTO_INVERT", "true")
    # Upscale small images so glyphs are big enough for Tesseract.
    ocr_upscale_min_width: int = int(os.getenv("OCR_UPSCALE_MIN_WIDTH", "1000"))
    # Otsu binarization to crisp black-on-white.
    ocr_binarize: bool = _flag("OCR_BINARIZE", "true")

    # printed-vs-handwritten heuristic thresholds
    conf_threshold: float = float(os.getenv("CLASSIFY_CONF_THRESHOLD", "50.0"))
    min_words: int = int(os.getenv("CLASSIFY_MIN_WORDS", "2"))
    min_alnum_ratio: float = float(os.getenv("CLASSIFY_MIN_ALNUM_RATIO", "0.50"))


settings = Settings()
