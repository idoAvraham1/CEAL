# CEAL Frontend ("Study Buddy")

Kid-facing frontend for CEAL (grades 5–9): an editorial landing page with the
mascot **Rad**, real Supabase auth (email/password) with a browser-verified
4-digit parent PIN, and a chat panel that renders coaching sessions from the
live n8n webhook (with a mock fallback for offline play).

Stack: Next.js 16 (App Router) · React 19 · Tailwind v4 · Supabase.

## Quick start

```bash
cd webapp
npm install          # if not already done
cp .env.local.example .env.local
npm run dev          # http://localhost:3000
```

Out of the box `NEXT_PUBLIC_USE_MOCK=true`, so the chat returns a sample session
and you can click through the whole UI without any backend. Auth screens render,
but real sign-up/sign-in needs Supabase keys (below).

## Environment (`.env.local`)

| Variable | What | Where |
| --- | --- | --- |
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase project URL | Supabase → Project Settings → API |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase anon key | same page |
| `N8N_WEBHOOK_URL` | CEAL webhook (Production URL after Publish) | n8n, e.g. `http://localhost:5678/webhook/ceal-session` |
| `NEXT_PUBLIC_USE_MOCK` | `true` = sample session, `false` = call the webhook | — |

## Going fully live (checklist)

1. **Supabase**: create a project, open SQL Editor, run
   [`supabase/schema.sql`](supabase/schema.sql). Then
   Authentication → Providers → Email → turn **off** "Confirm email" (so sign-up
   returns a session and can save the profile). Copy the URL + anon key into
   `.env.local`.
2. **Backend**: bring up the 4 services (`docker compose up` from the repo root)
   and make sure they have a valid `OPENAI_API_KEY` (OpenRouter).
3. **n8n**: Publish/activate the CEAL flow (one click) and copy its Production
   webhook URL into `N8N_WEBHOOK_URL`.
4. Set `NEXT_PUBLIC_USE_MOCK=false`, restart `npm run dev`.

Now: landing → sign up (student name, grade, parent email, PIN) → chat → type a
problem → live hints/twins → enter the PIN to reveal the answer.

## How it fits together

```
Browser ── /api/coach (Next proxy) ──► n8n webhook ──► guardrails · rag · session
   ▲                                        │
   └──────────── session JSON ◄─────────────┘
```

- The proxy ([`app/api/coach/route.ts`](app/api/coach/route.ts)) hides the
  webhook URL and avoids CORS. It sends `{ text, attempt, grade }`; the flow uses
  `text` + `attempt` (grade is forwarded for future grade-aware RAG).
- Auth lives behind a single seam ([`lib/auth.tsx`](lib/auth.tsx)) — Phase 2 can
  swap internals without touching the UI.
- The parent PIN is verified in the browser ([`lib/pin.ts`](lib/pin.ts)) against
  a salted SHA-256 hash. This is a **casual barrier**, not real security (the
  answer still reaches the browser). Phase 2 replaces it with a server-side
  reveal endpoint.

## Notes

- Grade band theming: grades 5–6 use a warmer accent, 7–9 the calmer indigo
  (`data-band` on the chat shell, see [`lib/theme.ts`](lib/theme.ts)).
- Session rendering is ported from the repo's `session-preview.html` into
  [`components/SessionCard.tsx`](components/SessionCard.tsx).
