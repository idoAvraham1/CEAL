"""OCR layer (pretrained Tesseract) behind an injectable provider.

`OcrResult` carries both the extracted text and the *signal* the classifier
needs (mean word confidence, word count, alphanumeric ratio). The provider is
injectable so tests run without the Tesseract binary installed.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Protocol

log = logging.getLogger("vision.ocr")


@dataclass
class OcrResult:
    text: str
    mean_confidence: float          # 0-100 (Tesseract scale)
    word_count: int                 # number of confident words
    alnum_ratio: float              # share of alphanumeric chars in `text`
    word_confidences: List[float] = field(default_factory=list)


def _alnum_ratio(text: str) -> float:
    stripped = [c for c in text if not c.isspace()]
    if not stripped:
        return 0.0
    return sum(c.isalnum() for c in stripped) / len(stripped)


class OcrProvider(Protocol):
    def analyze(self, image_bytes: bytes) -> OcrResult: ...


class TesseractOcrProvider:
    """Real provider: Pillow decodes the image, pytesseract runs OCR.

    Both imports are lazy so importing this module (e.g. in tests that inject a
    fake provider) does not require Pillow/Tesseract to be installed.
    """

    def __init__(self, lang: str = "eng", min_word_conf: float = 30.0):
        self.lang = lang
        self.min_word_conf = min_word_conf

    def analyze(self, image_bytes: bytes) -> OcrResult:
        import io

        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(image_bytes))
        data = pytesseract.image_to_data(
            image, lang=self.lang, output_type=pytesseract.Output.DICT
        )
        words: List[str] = []
        confs: List[float] = []
        for token, conf in zip(data.get("text", []), data.get("conf", [])):
            token = (token or "").strip()
            try:
                conf_val = float(conf)
            except (TypeError, ValueError):
                conf_val = -1.0
            if token and conf_val >= self.min_word_conf:
                words.append(token)
                confs.append(conf_val)

        text = " ".join(words)
        mean_conf = sum(confs) / len(confs) if confs else 0.0
        return OcrResult(
            text=text,
            mean_confidence=mean_conf,
            word_count=len(words),
            alnum_ratio=_alnum_ratio(text),
            word_confidences=confs,
        )


def make_ocr_result(text: str, mean_confidence: float, word_count: int) -> OcrResult:
    """Helper to build an OcrResult (used by tests' fake provider)."""
    return OcrResult(
        text=text,
        mean_confidence=mean_confidence,
        word_count=word_count,
        alnum_ratio=_alnum_ratio(text),
        word_confidences=[mean_confidence] * word_count,
    )
