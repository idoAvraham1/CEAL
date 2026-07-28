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
4. `generate_parent_answer` — final answer + ordered `solution_steps` +
   `concept_summary` (all parent-only).
5. `verify_answer` *(optional, `SESSION_VERIFY_ANSWER=true`)* — independently
   re-derives the main answer and self-corrects `parent_answer`/`solution_steps`.
   Extra LLM call; the heavy session path is deliberately allowed to be costly.
6. `diagnose_attempt` — only when the kid supplied an `attempt`: identifies the
   specific misconception (kid-safe, no answer). Emits `diagnosis`.
7. `generate_hints` — 3 progressive levels, no spoiler. When a misconception was
   diagnosed, hint 1 targets it and is flagged `targets_mistake: true`.
8. `generate_twins` — parameterized practice twins with a `difficulty` tier
   (`warm_up | at_level | stretch`) and their parent answers + steps.
9. `verify_twins` *(optional, same `SESSION_VERIFY_ANSWER` flag)* — same
   `verify()` / `verify.txt` path as the main problem, once per twin.
10. `anti_spoil_self_check` — audits hints, twin statements **and the kid-facing
   diagnosis text**; regenerate once on failure; else call guardrails
   `POST /v1/output/check` (`GUARDRAILS_URL`).
11. `package_session` — assemble `SessionResponse`, set `rag_hit` + `grounding`.

`solution_steps`, `concept_summary` and the full worked answer are **parent-only**
and are excluded from the kid-facing anti-spoil surface (rendered behind the
parent gate on the FE).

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
