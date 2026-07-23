# CEAL — Can't Escape Actual Learning

A math homework coach for Israeli students (math through ~grade 9). It gives
**progressive hints + practice twins** and keeps the **final answer parent-only**
— it never spoils the answer. App language: **English (V1)**.

Core graded path:

```
Test WebUI  →  n8n webhook  →  guardrails / vision / RAG / session  →  learning-session JSON
```

## Architecture (4 services, one host)

| Service    | Port | Role |
| ---------- | ---- | ---- |
| guardrails | 8001 | input safety (on-topic, injection, answer-hunting) + output anti-spoil audit |
| vision     | 8002 | classify `printed / handwritten / not_math`; OCR **printed only** |
| rag        | 8003 | skill playbooks + misconceptions + twin templates (ChromaDB + Ragas eval) |
| session    | 8004 | LangGraph session builder from **provided** `rag_context` — never calls RAG |

**Key rule:** n8n calls RAG, then passes `rag_context` into session. Session
never calls RAG. Empty/low-relevance context → `generic_fallback` playbook with
`rag_hit: false`.

See `docs/contracts.md` for the frozen API contracts and
`math-hintcoach-architecture.mmd` for the flow diagram.

## Repo layout

```
shared/          frozen contracts (schemas/), skills.yaml + loader, llm.py factory
services/        guardrails · vision · rag · session (each: app/ Dockerfile tests/ .env.example)
n8n/flows/       importable n8n workflow exports
webui-test/      minimal Gradio/Streamlit client that hits the n8n webhook
docs/            contracts · rag-corpus · langgraph · monitoring
docker-compose.yml + docker-compose.ec2.yml
```

## Run locally

Prereqs: Docker + Docker Compose (services target Python 3.11).

```bash
# 1. configure env per service (copy the examples, fill in your LLM key)
cp services/guardrails/.env.example services/guardrails/.env   # etc.

# 2. bring up all four services on localhost:8001-8004
docker compose up --build

# 3. smoke test
curl localhost:8001/healthz
curl -X POST localhost:8001/v1/input/check \
  -H 'content-type: application/json' \
  -d '{"text":"How do I find 20% of 80?"}'
```

Run tests without Docker (repo root on PYTHONPATH):

```bash
pip install -r services/guardrails/requirements.txt
make test-guardrails      # or: PYTHONPATH=. python -m pytest services/guardrails/tests -q
make skills-check         # prints the loaded skills taxonomy
```

## LLM provider (OpenRouter now, OpenAI later)

All LLM calls go through `shared/llm.py`. Switch provider by editing `.env`:

| Variable | OpenRouter (default) | OpenAI |
| --- | --- | --- |
| `MODEL_PROVIDER` | `openrouter` | `openai` |
| `MODEL_NAME` | `meta-llama/llama-3.1-8b-instruct` | `gpt-4.1-mini` |
| `JUDGE_MODEL_NAME` | same or cheaper | optional |
| `OPENAI_API_KEY` | OpenRouter key | OpenAI key |
| `OPENAI_BASE_URL` | `https://openrouter.ai/api/v1` | unset |

## How n8n maps to services

Webhook → input guardrails (8001) → intake branch (typed vs image; image →
vision 8002) → parser (`{problem_text, skill, attempt}`, validated against
`skills.yaml`) → RAG `/v1/query` (8003) → session `/v1/build` (8004, with
`rag_context`) → output guardrails (8001) → respond with session JSON.

Local n8n URLs: `http://localhost:800x` (n8n on host) or
`http://host.docker.internal:800x` (n8n in Docker). Flow exports live in
`n8n/flows/`.

## EC2 URL swap

Local publishes ports 8001–8004. On EC2 use the overlay so services are
internal-only and reachable by container DNS (`http://rag:8003`, …); expose
**only** the n8n webhook (+ SSH):

```bash
docker compose -f docker-compose.yml -f docker-compose.ec2.yml up --build -d
```

In n8n, swap the service base URLs from `localhost:800x` to the container names.

## Build status

- [x] Monorepo scaffold + frozen contracts + `skills.yaml` + `shared/llm.py`
- [x] **Guardrails** service + tests (30 tests)
- [x] **RAG**: primary Israeli grades 5–9 scope + playbooks + `student_grade` soft re-rank + Ragas golden coverage (see `docs/rag-corpus.md`)
- [x] **Session** (LangGraph): hints/twins/parent-answer, rag vs generic_fallback, anti-spoil self-check (9 tests)
- [x] **n8n** single flow (`n8n/flows/ceal.json`, typed + image branch) + **Streamlit test client** (`webui-test/`) — see `docs/n8n.md`
- [x] **Vision** (Route A: local Tesseract OCR heuristic, `printed|handwritten`, no trained model; 6 tests) — see `docs/vision.md`
- [ ] Monitoring wiring (vendor TBD)
- [ ] EC2 deploy

_Note: the local `.venv/` is macOS-specific — don't copy it when exporting.
On the target machine, run via Docker (`docker compose up`) or recreate a venv
and `pip install -r services/<svc>/requirements.txt`._

## Non-goals (first slice)

Full kid FE / coins economy · handwritten-math OCR solving · Hebrew · unrelated
features · merging into one API.
