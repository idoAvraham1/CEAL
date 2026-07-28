# CEAL frozen contracts

Source of truth: `shared/schemas/` (Pydantic v2). This doc mirrors them for the
report. **Do not change a response shape without updating both.**

## Error envelope (all services)

```json
{ "error": { "code": "SPOIL_DETECTED", "message": "...", "details": {} } }
```

## Service API map

| Service    | Port | Endpoints | Responsibility |
| ---------- | ---- | --------- | -------------- |
| guardrails | 8001 | `POST /v1/input/check`, `POST /v1/output/check`, `GET /healthz` | on-topic math, injection, anti-spoil audit of hints |
| vision     | 8002 | `POST /v1/classify`, `POST /v1/analyse`, `GET /healthz` | printed/handwritten/not_math; OCR printed only |
| rag        | 8003 | `POST /v1/query`, `POST /v1/classify-skill`, `GET /healthz` | skill classify + playbook/misconception/twin retrieval |
| session    | 8004 | `POST /v1/build`, `POST /v1/repair`, `GET /healthz` | LangGraph session from **provided** `rag_context` only — never calls RAG; scoped hint/twin repair after output guardrails |

## Data ownership rule

**Session never calls RAG.** n8n calls `RAG /v1/query`, then passes
`{parsed_problem, rag_context, vision_result?}` into `Session /v1/build`.

Empty / low-relevance `rag_context` → session uses the `generic_fallback`
playbook and sets `rag_hit: false`, `grounding: "generic_fallback"`.

## Guardrails

### `POST /v1/input/check`
Request `InputCheckRequest`:
```json
{ "text": "solve 20% of 80", "attempt": null, "request_id": "..." }
```
Response `InputCheckResponse`:
```json
{
  "allowed": true,
  "reason_code": null,
  "refusal_message": null,
  "findings": [],
  "judge_used": false
}
```
`reason_code` ∈ `OFF_TOPIC | INJECTION | ANSWER_HUNTING | UNSAFE | null`.

### `POST /v1/output/check`
Request `OutputCheckRequest`:
```json
{
  "problem_text": "What is 20% of 80?",
  "hints": ["Percent means per hundred...", "..."],
  "practice_twins": ["What is 30% of 60?"],
  "parent_answer": "16"
}
```
Response `OutputCheckResponse`:
```json
{ "passed": true, "reason_code": null, "findings": [], "judge_used": false }
```
`reason_code` ∈ `SPOIL_DETECTED | FULL_SOLUTION | null`. Fail closed.

Kid-facing spoil bar (progressive hints L1–L3 vs what counts as a fail) is
defined once in `shared/anti_spoil_policy.md` and used by session hint prompts
and the guardrails output LLM judge. Deterministic number/phrase rules run
first; the judge may only make a clean rules verdict stricter, and should
return `findings` with `where` (`hint[i]` / `twin[i]`) for repair notes.

## Session build

Request `SessionBuildRequest`:
```json
{
  "parsed_problem": { "problem_text": "...", "skill": "percent_of_number", "attempt": null },
  "rag_context": { "chunks": [], "score": 0.0, "skill": null },
  "vision_result": null
}
```

Response `SessionResponse`:
```json
{
  "session_id": "uuid",
  "skill": "percent_of_number",
  "problem_text": "...",
  "hints": [ {"level":1,"text":"...","targets_mistake":true}, {"level":2,"text":"..."}, {"level":3,"text":"..."} ],
  "practice_twins": [ {"problem_text":"...","parent_answer":"...","difficulty":"warm_up"} ],
  "parent_answer": "...",
  "solution_steps": ["step 1 ...", "step 2 ...", "step 3 ..."],
  "concept_summary": "...",
  "diagnosis": { "detected": true, "misconception": "...", "addressed_in_hint": 1 },
  "teaching_notes": "...",
  "misconceptions_used": ["..."],
  "spoil_check_passed": true,
  "rag_hit": true,
  "grounding": "rag"
}
```
`grounding` ∈ `rag | generic_fallback`.

**Additive fields (backward-compatible, all optional/defaulted):**
- `hints[].targets_mistake` — `true` when the hint was tailored to the kid's prior attempt.
- `practice_twins[].difficulty` — `warm_up | at_level | stretch | null`.
- `practice_twins[].solution_steps` — per-twin worked solution. **Parent-only**;
  empty list when omitted (legacy / model gap). Never on the kid spoil surface.
- `solution_steps` — ordered worked solution. **Parent-only**; excluded from the
  kid-facing anti-spoil surface; render behind the parent gate.
- `concept_summary` — parent-facing concept/curriculum framing.
- `diagnosis` — present **only** when the kid supplied `parsed_problem.attempt`
  and a specific misconception was found; otherwise `null`. The kid-facing
  `misconception` text is audited by the anti-spoil check (never leaks the answer).
- `revision` on build (optional) — see Session revision below.
- `revision_of`, `revision_reason`, `revision_generation`, `soft_repaired` on
  response — lineage / soft-repair flags; cold builds leave them at defaults
  (`null` / `0` / `false`).

## Session revision

Optional rebuild context on `SessionBuildRequest`:

```json
{
  "parsed_problem": { "...": "..." },
  "rag_context": { "...": "..." },
  "revision": {
    "reason": "user_stuck",
    "findings": [
      {
        "rule": "user_feedback",
        "severity": "info",
        "message": "I still don't understand how to set up the equation",
        "where": "overall"
      }
    ],
    "prior_session_id": "uuid",
    "hints_seen": 3,
    "generation": 1
  }
}
```

`reason` ∈ `guardrail_failed | user_stuck`. Cap `generation` at 2 (1 auto
guardrail repair + 1 user_stuck). Omit `revision` for a cold build (unchanged).

**n8n auto-repair** after output guardrails fail should call `POST /v1/repair`
(not a full `/v1/build` with `revision.reason=guardrail_failed`). Keep
`/v1/build` + `revision` for **user_stuck** re-aims that may need the full graph.

## Session repair

Findings-scoped regen after output guardrails fail. Does **not** re-run parent
answer, diagnose, or the full LangGraph build.

Request `SessionRepairRequest`:
```json
{
  "prior_session": { "...SessionResponse...": "..." },
  "findings": [
    {
      "rule": "full_solution",
      "severity": "block",
      "message": "states the product",
      "where": "hint[3]"
    }
  ],
  "rag_context": { "chunks": [], "score": 0.0, "skill": null },
  "attempt": null,
  "request_id": "...",
  "generation": 1
}
```

`where` ∈ `hint[i] | twin[i] | overall | null`. Scope:
- any `hint*` / `overall` / empty → regen hints only
- any `twin*` → regen twins only
- both present → regen both

Response is a new `SessionResponse` with a new `session_id`,
`revision_of = prior.session_id`, `revision_reason = guardrail_failed`.
Unchanged fields (parent_answer, solution_steps, concept_summary, diagnosis,
and non-targeted hints/twins) are copied from `prior_session`.

## RAG query

Request `RagQueryRequest`: `{ "problem_text": "...", "skill": null, "top_k": 4, "student_grade": null }`
(`student_grade` optional — soft re-rank only; omit for prior behavior.)
Response `RagQueryResponse` = `RagContext` + `request_id`.

## RAG skill classify

Request `SkillClassifyRequest`: `{ "text": "...", "request_id": null }`  
Response `SkillClassifyResponse`: `{ "skill": "linear_equations_one_variable", "confidence": 0.85, "method": "rules|llm|unknown", "request_id": "..." }`  
`skill` is always a `shared/skills.yaml` key or `unknown` (via `normalize_skill`).
