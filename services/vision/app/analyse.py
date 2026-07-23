"""Light OCR text cleanup for the PRINTED path only.

Fixes common OCR artifacts in a math context without being clever enough to
change the math. Deliberately conservative — we never invent characters.
"""

from __future__ import annotations

import re

# Unicode math symbols -> ASCII the rest of the pipeline expects.
_SYMBOL_FIXES = {
    "×": "x",
    "✕": "x",
    "÷": "/",
    "−": "-",   # unicode minus -> hyphen-minus
    "—": "-",
    "’": "'",
    "“": '"',
    "”": '"',
}


def clean_ocr_text(text: str) -> str:
    for bad, good in _SYMBOL_FIXES.items():
        text = text.replace(bad, good)
    # collapse whitespace/newlines
    text = re.sub(r"\s+", " ", text).strip()
    # normalize spacing around common operators (e.g. "3 x+ 5=20" tidy-up)
    text = re.sub(r"\s*([=+\-])\s*", r" \1 ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text
