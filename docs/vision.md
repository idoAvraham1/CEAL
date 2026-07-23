# CEAL vision (Route A — local OCR heuristic, no trained model)

> Decision: we do **not** train a CV model. The analyzer was always pretrained
> OCR; the classifier is derived from the OCR signal. Labels: `printed |
> handwritten` only (`not_math` dropped — see below).

## Endpoints

| Endpoint | Role | Model? |
| --- | --- | --- |
| `POST /v1/classify` | printed vs handwritten | none — OCR-signal heuristic |
| `POST /v1/analyse` | extract problem text (PRINTED only) | pretrained Tesseract OCR |

Both accept a `multipart/form-data` image field `file`.

## How the classifier works (no training)

Tesseract returns per-word confidences. Clean **printed** text OCRs with high
mean confidence and mostly alphanumeric characters; **handwritten** (or
unreadable) images make confidence collapse. `app/classifier.py` thresholds on:

- `mean_confidence >= CLASSIFY_CONF_THRESHOLD` (default 60)
- `word_count >= CLASSIFY_MIN_WORDS` (default 2)
- `alnum_ratio >= CLASSIFY_MIN_ALNUM_RATIO` (default 0.55)

All three → `printed`; otherwise → `handwritten`. Tune in
`services/vision/.env`.

### Why no `not_math`

A photo of a cat and a page of handwriting both produce weak OCR, so the
heuristic can't reliably separate `handwritten` from `not_math`. Off-topic
images are still caught **downstream**: printed images are OCR'd and the text
runs through the guardrails on-topic check in n8n, which returns `OFF_TOPIC`.

## `/v1/analyse` (printed only)

Runs OCR, re-checks the label, and:
- **printed** → returns cleaned `ocr_text` (`app/analyse.py` normalizes unicode
  math symbols and whitespace).
- **non-printed** → returns the label with `ocr_text: null` (never trust OCR
  from a non-printed image).

## n8n image branch (in the unified `n8n/flows/ceal.json`)

The image branch lives in the single CEAL workflow (see `docs/n8n.md`). To keep
n8n thin and avoid re-sending the binary twice, it calls **`/v1/analyse` once**
(analyse classifies internally):

```
Webhook → IF Image? (yes) → Vision Analyse (8002)
  → IF label == printed
       true  → Prep From OCR (text = ocr_text) → [shared tail: guardrails → RAG → session]
       false → Respond "please type it" (HANDWRITTEN refusal)
```

`/v1/classify` remains available as a standalone endpoint (and for a demo of the
classifier in isolation).

## Testing

`services/vision/tests/` injects a **fake OCR provider** (`set_provider`) so the
suite runs with no Tesseract binary: high-confidence text → printed,
low-confidence → handwritten, and analyse only returns text on the printed path.

## Local dependency

The Docker image installs the `tesseract-ocr` system binary. To run the service
outside Docker, install Tesseract locally (macOS: `brew install tesseract`).
