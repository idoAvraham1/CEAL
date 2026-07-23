"""Vision tests (Route A) with an injected fake OCR provider — no Tesseract.

Simulates the OCR signal:
  * clean, high-confidence text  -> printed
  * low-confidence / little text -> handwritten
and checks analyse only returns OCR text on the printed path.
"""

import io

from app.main import app, set_provider
from app.ocr import OcrProvider, OcrResult, make_ocr_result
from fastapi.testclient import TestClient

client = TestClient(app)


class FakeOcr(OcrProvider):
    def __init__(self, result: OcrResult):
        self.result = result

    def analyze(self, image_bytes: bytes) -> OcrResult:  # noqa: ARG002
        return self.result


def _file():
    return {"file": ("worksheet.png", io.BytesIO(b"not-a-real-image"), "image/png")}


PRINTED = make_ocr_result("What is 20% of 80 ?", mean_confidence=88.0, word_count=5)
HANDWRITTEN = make_ocr_result("x l e", mean_confidence=18.0, word_count=1)


def test_classify_printed():
    set_provider(FakeOcr(PRINTED))
    r = client.post("/v1/classify", files=_file())
    assert r.status_code == 200
    body = r.json()
    assert body["label"] == "printed"
    assert body["confidence"] >= 0.5
    assert body["ocr_text"] is None  # classify never returns text


def test_classify_handwritten():
    set_provider(FakeOcr(HANDWRITTEN))
    r = client.post("/v1/classify", files=_file())
    assert r.status_code == 200
    assert r.json()["label"] == "handwritten"


def test_analyse_printed_returns_clean_text():
    set_provider(FakeOcr(make_ocr_result("3 x + 5 = 20", mean_confidence=90.0, word_count=6)))
    r = client.post("/v1/analyse", files=_file())
    assert r.status_code == 200
    body = r.json()
    assert body["label"] == "printed"
    assert body["ocr_text"]  # non-empty extracted text
    assert "=" in body["ocr_text"]


def test_analyse_handwritten_refuses_ocr():
    set_provider(FakeOcr(HANDWRITTEN))
    r = client.post("/v1/analyse", files=_file())
    assert r.status_code == 200
    body = r.json()
    assert body["label"] == "handwritten"
    assert body["ocr_text"] is None  # never trust OCR from non-printed images


def test_analyse_cleanup_normalizes_symbols():
    set_provider(FakeOcr(make_ocr_result("area = 6 \u00d7 4", mean_confidence=85.0, word_count=5)))
    r = client.post("/v1/analyse", files=_file())
    body = r.json()
    assert "\u00d7" not in body["ocr_text"]  # unicode multiply replaced
    assert "x" in body["ocr_text"]
