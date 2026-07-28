# CEAL — Can't Escape Actual Learning

A math homework coach for Israeli students (grades 5–9). It gives
**progressive hints + practice twins** and keeps the **final answer parent-only**
— it never spoils the answer. App language: **English (V1)**.

Core graded path:

```
Next.js webapp  →  n8n webhook  →  guardrails / vision / RAG / session  →  learning-session JSON
```

General chat (non-coach) goes through the webapp’s `/api/chat` → Ollama Cloud.
Homework coaching (typed or worksheet photo) goes through `/api/coach` → n8n.
Details: [`webapp/README.md`](webapp/README.md).

## Architecture (4 services + webapp)

| Piece      | Port / path | Role |
| ---------- | ----------- | ---- |
| webapp     | `:3000`     | Kid FE: landing, auth, unified chat; coach via n8n |
| guardrails | `8001`      | input safety + output anti-spoil audit |
| vision     | `8002`      | classify `printed / handwritten / not_math`; OCR **printed only** |
| rag        | `8003`      | skill classify + playbook / misconception / twin retrieval |
| session    | `8004`      | LangGraph session builder from **provided** `rag_context` — never calls RAG |

**Key rule:** n8n calls RAG, then passes `rag_context` into session. Session
never calls RAG. Empty/low-relevance context → `generic_fallback` playbook with
`rag_hit: false`.

See [`docs/contracts.md`](docs/contracts.md) for API contracts,
[`docs/n8n.md`](docs/n8n.md) for the webhook flow, and
[`docs/langgraph.md`](docs/langgraph.md) for the session graph.

## Repo layout

```
shared/          schemas/, skills.yaml + loader, llm.py factory
services/        guardrails · vision · rag · session
webapp/          Next.js kid frontend (Supabase auth, chat, coach)
n8n/flows/       importable n8n workflow (`ceal.json`)
docs/            contracts · rag-corpus · langgraph · n8n · vision · monitoring
docker-compose.yml + docker-compose.ec2.yml
Makefile         test / up / skills-check helpers
```

## Run locally

Prereqs: Docker + Docker Compose (services target Python 3.11). For the FE:
Node 20+ and `npm` (see `webapp/README.md`).

```bash
# 1. configure env per service (copy the examples, fill in your LLM key)
cp services/guardrails/.env.example services/guardrails/.env   # etc. for vision/rag/session

# 2. bring up all four services on localhost:8001-8004
docker compose up --build
# or: make up

# 3. smoke test
curl localhost:8001/healthz
curl -X POST localhost:8001/v1/input/check \
  -H 'content-type: application/json' \
  -d '{"text":"How do I find 20% of 80?"}'

# 4. frontend (separate terminal)
cd webapp && cp .env.local.example .env.local && npm install && npm run dev
```

Run service tests without Docker (repo root on `PYTHONPATH`):

```bash
pip install -r services/guardrails/requirements.txt   # or the service under test
make test                 # all suites
make test-guardrails      # or test-rag / test-session / test-vision
make skills-check         # prints the loaded skills taxonomy
```

## LLM provider (OpenRouter now, OpenAI later)

All backend LLM calls go through `shared/llm.py`. Each service `.env` sets
**only the model var it uses**:

| Service | Model env | Typical OpenRouter value |
| --- | --- | --- |
| session | `MODEL_NAME` | `xiaomi/mimo-v2.5` |
| guardrails | `JUDGE_MODEL_NAME` | `meta-llama/llama-3.1-70b-instruct` |
| rag (classify) | `JUDGE_MODEL_NAME` | `meta-llama/llama-3.1-8b-instruct` |

Also set `OPENAI_API_KEY` + `OPENAI_BASE_URL=https://openrouter.ai/api/v1`
(or omit base URL for OpenAI).

Session optionally re-verifies the main parent answer **and each practice twin**
when `SESSION_VERIFY_ANSWER=true` (extra LLM calls via the same `verify.txt` path).

## How n8n maps to services

```
Webhook (typed JSON or multipart image)
  → IF image? → Vision /v1/analyse (printed only; handwritten → retype)
  → Guardrails Input /v1/input/check
  → Classify Skill /v1/classify-skill
  → RAG /v1/query → rag_context
  → Session /v1/build (optional revision)
  → Guardrails Output /v1/output/check
       fail + generation < 1 → one rebuild with revision.reason=guardrail_failed
  → Respond session JSON
```

The webapp keeps the session card and routes follow-up questions through
session-aware chat (no `user_stuck` rebuild). Flow export: `n8n/flows/ceal.json`.

Local n8n URLs: `http://localhost:800x` (n8n on host) or
`http://host.docker.internal:800x` (n8n in Docker).

## EC2 URL swap

Local publishes ports 8001–8004. On EC2 use the overlay so services are
internal-only and reachable by container DNS (`http://rag:8003`, …); expose
**only** the n8n webhook (+ SSH):

```bash
docker compose -f docker-compose.yml -f docker-compose.ec2.yml up --build -d
# or: make up-ec2
```

In n8n, swap the service base URLs from `localhost` / `host.docker.internal`
to the container names.

## Build status

- [x] Monorepo scaffold + frozen contracts + `skills.yaml` + `shared/llm.py`
- [x] **Guardrails** — input + output checks
- [x] **Vision** — Route A local Tesseract (`printed|handwritten|not_math`); see `docs/vision.md`
- [x] **RAG** — Israeli grades 5–9 primary scope, classify-skill, grade soft re-rank, Ragas golden set; see `docs/rag-corpus.md`
- [x] **Session** (LangGraph) — hints / twins / parent answer + steps, optional verify, diagnosis, soft-repair, revision lineage; see `docs/langgraph.md`
- [x] **n8n** single flow (`n8n/flows/ceal.json`) — typed + image, classify → RAG → build, one guardrail repair rebuild
- [x] **Webapp** — Next.js Study Buddy (landing, `/for-parents`, auth, unified chat + coach + PIN unlock)
- [ ] Monitoring wiring (vendor TBD; see `docs/monitoring.md`)
- [ ] EC2 deploy

## Non-goals (current slice)

Hebrew UI · coins economy · handwritten-math OCR solving ·
merging the four services into one API · server-side parent PIN reveal
(Phase 1 PIN is browser-gated).
