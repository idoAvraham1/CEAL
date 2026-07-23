"""Vision runtime config (env-driven). Route A: OCR heuristic."""

from __future__ import annotations

import os


class Settings:
    service_name: str = "vision"
    port: int = int(os.getenv("PORT", "8002"))

    ocr_lang: str = os.getenv("OCR_LANG", "eng")

    # printed-vs-handwritten heuristic thresholds
    conf_threshold: float = float(os.getenv("CLASSIFY_CONF_THRESHOLD", "60.0"))
    min_words: int = int(os.getenv("CLASSIFY_MIN_WORDS", "2"))
    min_alnum_ratio: float = float(os.getenv("CLASSIFY_MIN_ALNUM_RATIO", "0.55"))


settings = Settings()
