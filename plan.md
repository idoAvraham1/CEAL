---
name: Math Coach Services
overview: Professional contract-first build of CEAL — four FastAPI microservices for the math hint coach, wired by n8n (Session never calls RAG), with OpenRouter-first LLM abstraction, Ragas gates, skills.yaml taxonomy, and localhost-published ports for local dev.
todos:
  - id: scaffold-repo
    content: "Create CEAL monorepo: 4 services, shared schemas, skills.yaml, llm.py, docker-compose, docs"
    status: pending
  - id: llm-abstraction
    content: Add shared/llm.py provider factory (OpenRouter/OpenAI via env) used by session + guardrails judges
    status: pending
  - id: impl-guardrails
    content: Implement real guardrails service + input/output tests
    status: pending
  - id: impl-rag
    content: "Implement RAG service, seed corpus tagged by skills.yaml, query API + Ragas eval meeting thresholds; grades 5–9 primary scope + student_grade soft re-rank"
    status: completed
  - id: impl-session
    content: "Implement LangGraph session builder (rag_context in only; generic fallback if low-relevance); OpenRouter via get_chat_model()"
    status: pending
  - id: wire-n8n-typed
    content: "Build n8n typed-path: guardrails → parse → RAG tool → session_build → output guardrails + test WebUI"
    status: pending
  - id: impl-vision
    content: "Vision: fine-tune MobileNetV2/EfficientNet-B0 head (printed/handwritten/not_math) + EasyOCR/Tesseract for printed only"
    status: pending
  - id: add-monitoring
    content: "Integrate LLM/app monitoring (repo TBD — user will provide; wire traces for RAG+session)"
    status: pending
  - id: ec2-deploy
    content: "EC2: one host, four containers on internal Docker network; publish only n8n webhook publicly"
    status: pending
isProject: false
---

# CEAL — Professional Build Plan

**CEAL** = Can’t Escape Actual Learning  
Math homework coach: hints + practice twins, parent-gated final answer, no spoilers.

## Clarifications locked for this plan

- **App name:** CEAL
- **Product language:** English V1 (Hebrew later). Keeps OCR, RAG corpus, and prompts consistent.
- **LLM for generation:** **OpenRouter-first**, OpenAI-compatible. LangGraph/session and any LLM judges call a shared `get_chat_model()` factory only — never hardcode a provider inside nodes. Switch to OpenAI later by changing env vars only. n8n agent LM node can use OpenRouter or Gemini independently. Local Llama.cpp only where the course requires it for RAG insight generation if needed; retrieval embeddings via sentence-transformers.
- **RAG evaluation:** [Ragas](https://github.com/explodinggradients/ragas) with fixed golden set under `services/rag/evals/` and **provisional pass thresholds** (see RAG section). Adjust ±0.05 after first baseline run; “done” means thresholds met, not vibes.
- **Skills taxonomy:** single source of truth at `shared/skills.yaml` — RAG tags, parser enum, and session validation all load from it.
- **RAG ownership:** **Session never calls RAG.** n8n AI Agent calls `RAG /v1/query`, then passes `{parsed_problem, rag_context, vision_result?}` into `Session /v1/build`.
- **Monitoring:** Required. Exact GitHub/product TBD (you’ll provide later). Reserve request IDs + traces around RAG + session; do not block implementation.
- **Repo:** create `ceal` at `C:\Users\idoav\Desktop\ceal` (default) after plan approval unless you specify another path.
- **Four services:** keep separate FastAPI apps. Primary justification: vision’s heavier stack (torch, image/OCR libs) and process isolation so vision OOM/crash does not take down guardrails/RAG/session. Also matches course microservice shape.
- **Networking:**
  - **Local build/test:** publish `localhost:8001–8004` so you can curl/Postman each service and wire n8n to those URLs.
  - **EC2 later:** microservices on **internal Docker network only** (not publicly published). Expose **n8n webhook** (and SSH) publicly; prefer self-hosting n8n on the same host so it reaches services by container DNS. If n8n is remote, restrict SG to n8n IPs + shared secret — not `0.0.0.0/0` on API ports.

## What “professional, no stubs” means here

Not “fake responses.” It means:

1. Freeze **OpenAPI contracts** first.
2. Implement each service to those contracts with **real logic**.
3. Integration-test the service alone.
4. Only then wire it into n8n.
5. No changing response shapes mid-flight.

Vertical slice order still applies: **typed problem path first**, then vision. Vision is real when built — just not blocking session brain.

## LLM provider abstraction (OpenRouter now, OpenAI later)

All LangGraph nodes and LLM-based judges go through a single factory. No node imports a vendor SDK directly.

**Shared module:** `shared/llm.py`

```python
from langchain_openai import ChatOpenAI
import os

def get_chat_model(*, temperature: float = 0.2) -> ChatOpenAI:
    return ChatOpenAI(
        model=os.environ["MODEL_NAME"],
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.getenv("OPENAI_BASE_URL"),  # set for OpenRouter; empty for OpenAI
        temperature=temperature,
    )

def get_judge_model(*, temperature: float = 0.0) -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("JUDGE_MODEL_NAME", os.environ["MODEL_NAME"]),
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.getenv("OPENAI_BASE_URL"),
        temperature=temperature,
    )
```

**Env (V1 default = OpenRouter):**

| Variable | OpenRouter now | OpenAI later |
|---|---|---|
| `MODEL_PROVIDER` | `openrouter` | `openai` |
| `MODEL_NAME` | e.g. `meta-llama/llama-3.1-8b-instruct` | e.g. `gpt-4.1-mini` |
| `JUDGE_MODEL_NAME` | same or cheaper | optional separate |
| `OPENAI_API_KEY` | OpenRouter key | OpenAI key |
| `OPENAI_BASE_URL` | `https://openrouter.ai/api/v1` | unset / omit |

Switch provider = change `.env` only. Prompts live in `services/session/prompts/` (and guardrails prompts). Session quality does not require a frontier model; upgrade `MODEL_NAME` only if hint quality is weak.

**Rule:** if a node hardcodes OpenAI/OpenRouter, reject in review.

## Architecture (runtime)

```mermaid
flowchart LR
  WebUI[Test_WebUI] --> n8n[n8n_webhook]
  n8n --> GR[guardrails_8001]
  n8n --> VIS[vision_8002]
  n8n --> Agent[n8n_AI_Agent]
  Agent --> RAG[rag_8003]
  Agent --> SES[session_8004]
  RAG --> Mon[Monitoring_TBD]
  SES --> Mon
```

n8n stays thin: webhook → guardrails → intake branch → parser → **RAG tool** → **session_build** (with `rag_context`) → output guardrails → session JSON.  
Heavy work lives in services. **No session→RAG HTTP link.**

## Repo layout

```text
ceal/
  README.md
  docker-compose.yml
  shared/
    schemas/
    openapi/
    skills.yaml       # single source of truth for skill keys
    skills.py         # loader/validator for skills.yaml
    llm.py
  services/
    guardrails/
    vision/
    rag/
      evals/          # Ragas golden set + eval runner
    session/
      fallback/       # generic ungrounded HS tutoring playbook
  n8n/
    flows/
  webui-test/
  docs/
    contracts.md
    rag-corpus.md
    langgraph.md
    monitoring.md
```

Each service: `app/main.py`, `Dockerfile`, `requirements.txt`, `tests/`, `.env.example`.

## Skills taxonomy

- `shared/skills.yaml` lists every allowed skill key (e.g. `percent_of_number`, `long_division`, …).
- RAG documents are tagged only with those keys.
- n8n parser / Information Extractor skill field is validated against the same list.
- Session rejects or remaps unknown skills before generation.
- Ragas golden set uses the same keys.

## Shared contracts (freeze before code)

### Session response (product core)

```json
{
  "session_id": "uuid",
  "skill": "percent_of_number",
  "problem_text": "...",
  "hints": [
    {"level": 1, "text": "..."},
    {"level": 2, "text": "..."},
    {"level": 3, "text": "..."}
  ],
  "practice_twins": [
    {"problem_text": "...", "parent_answer": "..."}
  ],
  "parent_answer": "...",
  "teaching_notes": "...",
  "misconceptions_used": ["..."],
  "spoil_check_passed": true,
  "rag_hit": true,
  "grounding": "rag"
}
```

- `grounding`: `"rag"` | `"generic_fallback"`
- `rag_hit`: false when context empty / below relevance threshold

### Session build request

```json
{
  "parsed_problem": {
    "problem_text": "...",
    "skill": "percent_of_number",
    "attempt": null
  },
  "rag_context": {
    "chunks": [],
    "score": 0.0,
    "skill": null
  },
  "vision_result": null
}
```

### Service APIs

| Service    | Endpoints                                       | Responsibility |
| ---------- | ----------------------------------------------- | -------------- |
| guardrails | `POST /v1/input/check`, `POST /v1/output/check` | on-topic math, injection, anti-spoil audit of hints |
| vision     | `POST /v1/classify`, `POST /v1/analyse`         | printed/handwritten/not_math; OCR printed only |
| rag        | `POST /v1/query`                                | playbook + misconceptions + twin templates by skill |
| session    | `POST /v1/build`                                | LangGraph session from **provided** `rag_context` only — **never calls RAG** |

Error envelope (all services):

```json
{ "error": { "code": "SPOIL_DETECTED", "message": "...", "details": {} } }
```

## Service specs (implement fully, in order)

### 1. Guardrails (start here)

- Input: reject non-math, jailbreak/injection, answer-hunting prompts aimed at bypassing hints.
- Output: scan generated hints/twins for leaked final answer / full worked solution; fail closed.
- Stack: FastAPI + rule engine + LLM judge via `get_judge_model()`.
- Tests: 10+ input cases, 10+ output leak cases.

### 2. RAG (+ Ragas)

- ChromaDB + HuggingFace embeddings.
- Corpus (min ~40–80 docs), tagged with `shared/skills.yaml` keys; documented in `docs/rag-corpus.md`:
  - skill playbooks
  - misconception cards
  - practice twin templates
- `POST /v1/query` returns cited chunks + normalized `skill` key + relevance `score`.
- Seed script committed; deterministic collection name.
- Unit/integration tests: known skill → expected playbook id; unknown skill → low score / empty chunks (n8n/session handle fallback).
- **Ragas eval suite** (`services/rag/evals/`):
  - Golden set: skill query → expected relevant doc ids / playbook themes
  - Metrics: context relevance, faithfulness (short grounded teaching summary when used), retrieval **hit-rate@3**
  - Runnable via `python -m evals.run_ragas`; reports under `evals/reports/` (gitignored except a sample)
  - **Provisional pass thresholds (living gates):**
    - hit-rate@3 ≥ **0.80**
    - context relevance ≥ **0.70**
    - faithfulness ≥ **0.75** (when summary-from-context path is evaluated)
    - wrong niche playbook on unknown/distractor queries ≤ ~**20%** (else low-score → fallback path)
  - After first real run, thresholds may move ±0.05; document final numbers in `docs/rag-corpus.md`

### 3. Session (LangGraph) — product brain

**Does not HTTP-call RAG.** Uses `rag_context` from the request.

If `rag_context` is empty or `score` below threshold → load `session/fallback/` generic HS tutoring playbook; set `rag_hit: false`, `grounding: "generic_fallback"`. Still return a full session (hints + twins + parent answer).

LangGraph nodes (documented in `docs/langgraph.md`) call `get_chat_model()` / `get_judge_model()` only:

1. `normalize_problem`
2. `resolve_skill` (from parsed skill + skills.yaml; align with rag_context.skill when present)
3. `select_grounding` (rag vs generic_fallback)
4. `generate_hints` (3 levels, no spoil; use attempt if present)
5. `generate_twins`
6. `generate_parent_answer`
7. `anti_spoil_self_check` → regenerate once if fail → else call guardrails output
8. `package_session`

Tests: golden problems assert no `parent_answer` substring inside hints; empty-RAG fixture asserts fallback path. Models injectable in tests.

### 4. Vision (after typed path works E2E)

- `/v1/classify`: **transfer learning** — freeze MobileNetV2 or EfficientNet-B0 backbone, fine-tune classification head only on labels `printed | handwritten | not_math`.
- Dataset: ≥200 augmented images; training script + checkpoint; report test accuracy.
- `/v1/analyse`: **pretrained OCR only** (EasyOCR or Tesseract) + light regex cleanup for common OCR errors — **printed path only**.
- `handwritten` / `not_math`: structured refusal codes; **no OCR**; do not trust any extracted text.
- Tests: classify fixtures; analyse sample printed worksheet.

### 5. Monitoring (deferred wiring)

- Placeholder in architecture and `docs/monitoring.md`.
- When you provide the GitHub/product name: add SDK to RAG + session (and optionally guardrails), propagate `request_id` / `session_id`, trace retrieval + generation spans.
- Does not change service contracts.

## n8n flow (after services 1–3 work on typed path)

1. Webhook  
2. Input guardrails HTTP  
3. IF allowed  
4. IF image / typed  
5. Vision classify → handwritten / not_math / printed  
6. Analyse if printed  
7. Information Extractor / parser → `{problem_text, skill, attempt}` validated against `skills.yaml`  
8. AI Agent (or HTTP) **`rag_query`** → `rag_context`  
9. AI Agent (or HTTP) **`session_build`** with `{parsed_problem, rag_context, vision_result?}`  
10. Output guardrails HTTP  
11. Respond with session JSON  

Local dev URLs example: `http://host.docker.internal:8001` … `:8004` (Windows + n8n in Docker) or `http://localhost:800x` if n8n is on the host.

Export JSON to `n8n/flows/`.

## Config & professionalism checklist

- `.env.example` per service; no secrets in git; document `MODEL_NAME`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `JUDGE_MODEL_NAME`  
- `docker-compose.yml`: 4 services + named network; **publish ports for local**; compose overlay/docs for EC2 internal-only  
- Healthchecks: `GET /healthz`  
- Structured logging (request id)  
- Timeouts/retries documented for n8n HTTP nodes  
- Pin dependency versions  
- One `make test` or script running all service tests + Ragas eval entrypoint  
- LLM calls only via `shared/llm.py` (OpenRouter default)  
- Skill keys only via `shared/skills.yaml`

## Implementation sequence (no fake APIs)

1. Scaffold **CEAL** monorepo + shared schemas + **`skills.yaml`** + compose + **`shared/llm.py`**
2. **Guardrails** complete + tests
3. **RAG** complete + seed + unit tests + **Ragas** meeting thresholds
4. **Session/LangGraph** complete + tests (typed input; RAG context injected; fallback path tested)
5. Wire **n8n typed path** + test WebUI Docker against **localhost-published** ports
6. **Vision** complete + tests (transfer-learn classify + EasyOCR/Tesseract)
7. Extend n8n image branches
8. Plug in **monitoring** once repo is chosen
9. EC2: one host, four containers **internal**; publish **n8n webhook only**
10. Optional: flip `.env` to OpenAI for higher-quality demos

## Out of scope for first production slice (still designed, not blocking)

- Coins / attempt loop API (separate endpoint later; session contract stays stable)
- Full kid FE (test WebUI only)
- Hebrew corpus
- Handwritten OCR solving (classify → ask to retype only)
- Choosing the monitoring vendor until you recall the repo

## Success criteria

- Typed problem through n8n returns valid CEAL session JSON with 3 non-spoiling hints, twins, parent answer  
- Empty/low-relevance RAG still returns a session via **generic_fallback** with `rag_hit: false`  
- Output guardrails catch intentional spoil fixtures  
- RAG Ragas gates met (hit@3 ≥ 0.80, context relevance ≥ 0.70, faithfulness ≥ 0.75 where applicable)  
- Vision routes printed/handwritten/not_math; OCR only on printed  
- Local: services reachable on localhost for n8n wiring  
- EC2: APIs not publicly exposed; n8n webhook is the public entry  
- Monitoring hooks documented; SDK wired when tool is confirmed