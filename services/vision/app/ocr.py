"""OCR layer (pretrained Tesseract) behind an injectable provider.

`OcrResult` carries both the extracted text and the *signal* the classifier
needs (mean word confidence, word count, alphanumeric ratio). The provider is
injectable so tests run without the Tesseract binary installed.

`TesseractOcrProvider` preprocesses the image before OCR (grayscale, upscale,
autocontrast, auto-invert light-on-dark, Otsu binarize) and uses `--psm 6`.
This is what lets a *photo of a printed equation* (dark-mode screenshot, small
region, math font) actually OCR instead of collapsing to "unreadable" — the
bug that previously mislabeled clean printed math as handwritten.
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


def _otsu_threshold(hist: List[int], total: int) -> int:
    """Classic Otsu threshold from a 256-bin grayscale histogram."""
    sum_all = sum(i * h for i, h in enumerate(hist))
    sum_b = 0.0
    w_b = 0
    max_var = -1.0
    threshold = 127
    for i, h in enumerate(hist):
        w_b += h
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += i * h
        mean_b = sum_b / w_b
        mean_f = (sum_all - sum_b) / w_f
        var_between = w_b * w_f * (mean_b - mean_f) ** 2
        if var_between > max_var:
            max_var = var_between
            threshold = i
    return threshold


def preprocess_image(
    image,
    *,
    auto_invert: bool = True,
    upscale_min_width: int = 1000,
    binarize: bool = True,
):
    """Return a cleaned grayscale PIL image ready for Tesseract."""
    from PIL import ImageOps

    img = image.convert("L")  # grayscale

    # Upscale small images (glyphs too small OCR poorly).
    if upscale_min_width and img.width < upscale_min_width:
        scale = upscale_min_width / float(img.width)
        img = img.resize((int(img.width * scale), int(img.height * scale)))

    img = ImageOps.autocontrast(img)

    total = img.width * img.height
    hist = img.histogram()

    # Auto-invert light-on-dark images (Tesseract expects dark-on-light).
    if auto_invert and total:
        mean_brightness = sum(i * c for i, c in enumerate(hist)) / total
        if mean_brightness < 128:
            img = ImageOps.invert(img)
            hist = img.histogram()

    # Otsu binarization -> crisp black text on white.
    if binarize and total:
        thr = _otsu_threshold(hist, total)
        img = img.point(lambda p, t=thr: 255 if p > t else 0)

    return img


class OcrProvider(Protocol):
    def analyze(self, image_bytes: bytes) -> OcrResult: ...


class TesseractOcrProvider:
    """Real provider: Pillow decodes + preprocesses, pytesseract runs OCR.

    Both imports are lazy so importing this module (e.g. in tests that inject a
    fake provider) does not require Pillow/Tesseract to be installed.
    """

    def __init__(
        self,
        lang: str = "eng",
        min_word_conf: float = 0.0,
        psm: str = "6",
        auto_invert: bool = True,
        upscale_min_width: int = 1000,
        binarize: bool = True,
    ):
        self.lang = lang
        self.min_word_conf = min_word_conf
        self.psm = str(psm)
        self.auto_invert = auto_invert
        self.upscale_min_width = upscale_min_width
        self.binarize = binarize

    def analyze(self, image_bytes: bytes) -> OcrResult:
        import io

        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(image_bytes))
        image = preprocess_image(
            image,
            auto_invert=self.auto_invert,
            upscale_min_width=self.upscale_min_width,
            binarize=self.binarize,
        )
        data = pytesseract.image_to_data(
            image,
            lang=self.lang,
            config=f"--psm {self.psm}",
            output_type=pytesseract.Output.DICT,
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
