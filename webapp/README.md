# CEAL Frontend ("Study Buddy")

Kid-facing frontend for CEAL (grades 5–9): branded landing + `/for-parents`,
Supabase auth with a browser-verified 4-digit parent PIN, and a **unified chat
thread** — general talk via **Ollama Cloud**, homework coaching via the **n8n**
webhook (text or worksheet photo).

Stack: Next.js 16 (App Router) · React 19 · Tailwind v4 · Supabase · Ollama Cloud.

## Quick start

```bash
cd webapp
npm install
cp .env.local.example .env.local
npm run dev          # http://localhost:3000
```

With `NEXT_PUBLIC_USE_MOCK=true` (default), **Coach this** / photo returns a
sample session. General **Send** chat works without Ollama too (stub reply until
you add `OLLAMA_API_KEY`).

## Environment (`.env.local`)

| Variable | What |
| --- | --- |
| `NEXT_PUBLIC_SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase project API |
| `N8N_WEBHOOK_URL` | CEAL webhook after Publish, e.g. `http://localhost:5678/webhook/ceal-session` |
| `NEXT_PUBLIC_USE_MOCK` | `true` = sample coach sessions; `false` = live webhook |
| `OLLAMA_API_KEY` | [ollama.com/settings/keys](https://ollama.com/settings/keys) |
| `OLLAMA_MODEL` | e.g. `llama3.1` |
| `OLLAMA_BASE_URL` | default `https://ollama.com/api` |

## Going fully live

1. Supabase: run [`supabase/schema.sql`](supabase/schema.sql); turn **off** Confirm email; paste URL + anon key.
2. Backend: `docker compose up` + valid OpenRouter key on session/guardrails.
3. n8n: activate CEAL flow; set `N8N_WEBHOOK_URL`; `NEXT_PUBLIC_USE_MOCK=false`.
4. Ollama: set `OLLAMA_API_KEY` (+ model); restart `npm run dev`.

## Chat behaviour

| Action | Backend |
| --- | --- |
| **Send** (text only) | `POST /api/chat` → Ollama Cloud; if a session card is in the thread, kid-safe session context is attached for follow-ups |
| **Coach this** | `POST /api/coach` JSON → n8n session |
| **Attach photo** | `POST /api/coach` multipart `file` → n8n vision branch |
| **Ask Rad in chat** (after all hints) | Focuses the composer; Send clarifies that session — does **not** rebuild |

Session rebuilds happen only inside n8n when **output guardrails** fail (one auto repair). Conversation titles come from the first user message (sidebar rename sticks).

```
Send  ──► /api/chat ──► Ollama Cloud (+ optional session context)
Coach / photo ──► /api/coach ──► n8n ──► guardrails · vision · rag · session
```

## Pages

- `/` — hero with compact preview (not a full session dump)
- `/for-parents` — how PIN / hints / twins work
- `/login`, `/signup` — branded auth shell
- `/chat` — unified thread + sticky composer

## Notes

- Parent PIN is still a **browser** gate (Phase 1). Server-side reveal is later.
- Grade band theming: 5–6 warmer, 7–9 indigo (`lib/theme.ts`).
