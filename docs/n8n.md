# CEAL n8n flow

Export: `n8n/flows/ceal.json` — a **single** workflow with one webhook that
handles both typed text and image uploads (matching the architecture diagram's
`Image uploaded?` branch). n8n stays **thin**: it orchestrates HTTP calls to the
four EC2 services; all heavy logic lives in the services.

## Flow

```
Webhook (POST /webhook/ceal-session)   accepts typed JSON OR multipart image
  → IF Image?
        no  (typed) → Prep Typed      (Code: request_id + {text, attempt})
        yes (image) → Vision Analyse  (HTTP 8002 /v1/analyse, sends file once)
                      → IF Printed?
                            no  → Respond Retype   (handwritten → "please type it")
                            yes → Prep From OCR     (text = ocr_text)
  → Prep Problem         (Code: converges BOTH branches → {text, attempt})
  → Guardrails Input     (HTTP 8001 /v1/input/check — before classify/RAG)
  → IF Allowed?
        false → Respond Refusal
        true  → Classify Skill       (HTTP 8003 /v1/classify-skill → skill key)
              → Parse Problem        (Code: attach skill → parsed_problem)
              → RAG Query            (HTTP 8003 /v1/query → rag_context)
              → Build Session        (HTTP 8004 /v1/build with rag_context)
              → Guardrails Output    (HTTP 8001 /v1/output/check, anti-spoil)
              → IF passed?           → Respond Session
              → IF Can Repair?       (revision_generation < 1)
                    true  → Map Guardrail Revision
                          → Build Session Repair  (HTTP 8004 /v1/repair)
                          → Guardrails Output Repair
                          → Respond Session Repair
                    false → Respond Soft
```

Matches the locked architecture: **n8n calls RAG, then passes `rag_context`
into Session.** Session never calls RAG. The image branch calls `/v1/analyse`
**once** (it classifies internally) to avoid re-sending the binary. Typed and
OCR paths converge on **Prep Problem**. **Input guardrails run before skill
classification** so blocked/off-topic traffic never hits classify or RAG.

### Guardrail repair (scoped)

On output fail (once): **Map Guardrail Revision** builds a
`SessionRepairRequest` (`prior_session` = Build Session body, `findings` with
`where` from the check). **Build Session Repair** posts to
`POST /v1/repair` (timeout ~120s) — regenerates only hints and/or twins flagged
by findings, not a full `/v1/build`.

### Skill classification

`Classify Skill` (only on the allowed path) posts `{ text, request_id }` to
`POST /v1/classify-skill` on the RAG service. Response
`{ skill, confidence, method }` is attached onto `parsed_problem` before RAG
query. Allowed labels come from `shared/skills.yaml` (plus `unknown`).

## Service URLs

The export uses `http://host.docker.internal:800x` (n8n in Docker on the same
host reaching services published on the host). If you run n8n directly on the
host instead, swap to `http://localhost:800x` in the four HTTP nodes.

**EC2:** services are internal-only; swap the HTTP node URLs to the container
DNS names on the shared `ceal` network:

| local | EC2 (internal) |
| --- | --- |
| `http://host.docker.internal:8001` | `http://guardrails:8001` |
| `http://host.docker.internal:8003` | `http://rag:8003` |
| `http://host.docker.internal:8004` | `http://session:8004` |

Only the n8n webhook is exposed publicly.

## Run it end-to-end (local)

1. Bring up the services (session needs an OpenRouter key in
   `services/session/.env`; RAG best with `RAG_EMBEDDER=hf`):
   ```bash
   docker compose up --build
   ```
2. Start n8n (Docker) and **Import from File** → `n8n/flows/ceal.json`.
3. Open the workflow; copy the Webhook **Test URL** (looks like
   `http://localhost:5678/webhook-test/ceal-session`). Click **Execute workflow**
   to arm it, or **Activate** for the Production URL
   (`.../webhook/ceal-session`).
4. Point the test client at it:
   ```bash
   WEBHOOK_URL=http://localhost:5678/webhook/ceal-session \
     streamlit run webui-test/app.py
   ```
5. Submit "What is 20% of 80?" and inspect the returned session (hints, twins,
   grounding, spoiler-safe flag; parent answer behind an expander).

## Direct smoke test (no n8n)

Validate the exact chain n8n performs, straight against the running services:

```bash
# 1) input guardrails
curl -s localhost:8001/v1/input/check -H 'content-type: application/json' \
  -d '{"text":"What is 20% of 80?"}'

# 2) RAG (n8n parser would set skill; here we pass it directly)
RAG=$(curl -s localhost:8003/v1/query -H 'content-type: application/json' \
  -d '{"problem_text":"What is 20% of 80?","skill":"percent_of_number","top_k":4}')

# 3) session build with the rag_context from step 2
curl -s localhost:8004/v1/build -H 'content-type: application/json' \
  -d "{\"parsed_problem\":{\"problem_text\":\"What is 20% of 80?\",\"skill\":\"percent_of_number\"},\"rag_context\":$RAG}"

# 4) output guardrails anti-spoil audit (feed the session's hints/twins/parent_answer)
```

Step 3 needs `services/session/.env` populated with your OpenRouter key.

## Notes / gotchas

- Node param schemas vary slightly across n8n versions; if a node shows a
  validation warning after import, open it once and re-save (the expressions are
  version-agnostic).
- Timeouts are set generously on `Build Session` (LLM generation).
- **Image uploads:** post `multipart/form-data` with the image under field
  `file` (plus optional `attempt`). `IF Image?` detects the binary; the
  `Vision Analyse` node reads it via `inputDataFieldName: "file"` — match this to
  your client's field name. See `docs/vision.md`.
- The typed test client posts JSON `{text, attempt}` to the same webhook.
