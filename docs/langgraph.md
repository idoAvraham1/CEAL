# CEAL session LangGraph

> Status: **implemented** in `services/session/app/graph.py` (real LangGraph
> `StateGraph`). Content generation goes through an injectable
> `ContentGenerator` (LLM via `shared/llm.py`; a deterministic fake is used in
> tests). The graph adds a `bump_regen` node to count regenerations.

The session service is the product brain. It **does not HTTP-call RAG**; it uses
the `rag_context` passed in the request. All LLM calls go through
`shared/llm.py` (`get_chat_model()` / `get_judge_model()`) — no node imports a
vendor SDK.

## Nodes

1. `normalize_problem` — clean problem_text, strip noise, keep attempt.
2. `resolve_skill` — canonicalize `parsed.skill` via `shared/skills.py`; align
   with `rag_context.skill` when present; `unknown` → fallback.
3. `select_grounding` — if `rag_context.chunks` empty or `score` below
   `RAG_SCORE_THRESHOLD` → `generic_fallback`; else `rag`.
4. `generate_hints` — 3 progressive levels, no spoiler; uses `attempt` if given.
5. `generate_twins` — parameterized practice twins (+ their parent answers).
6. `generate_parent_answer` — full worked answer (parent-only).
7. `anti_spoil_self_check` — regenerate once on failure; else call guardrails
   `POST /v1/output/check` (`GUARDRAILS_URL`).
8. `package_session` — assemble `SessionResponse`, set `rag_hit` + `grounding`.

## Grounding outcomes

| rag_context | grounding | rag_hit |
| --- | --- | --- |
| chunks present, score ≥ threshold | `rag` | true |
| empty or score < threshold | `generic_fallback` | false |

## Fallback playbook

`services/session/fallback/` holds a generic (ungrounded) K–9 tutoring playbook
used when RAG misses. Still returns a full session: 3 hints + twins + parent
answer.

## Testing

- Golden problems assert no `parent_answer` substring appears in any hint.
- Empty-RAG fixture asserts the `generic_fallback` path.
- Models are injectable so tests run without network / API keys.
