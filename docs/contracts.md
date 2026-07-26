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
| session    | 8004 | `POST /v1/build`, `GET /healthz` | LangGraph session from **provided** `rag_context` only — never calls RAG |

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

## RAG query

Request `RagQueryRequest`: `{ "problem_text": "...", "skill": null, "top_k": 4, "student_grade": null }`
(`student_grade` optional — soft re-rank only; omit for prior behavior.)
Response `RagQueryResponse` = `RagContext` + `request_id`.

## RAG skill classify

Request `SkillClassifyRequest`: `{ "text": "...", "request_id": null }`  
Response `SkillClassifyResponse`: `{ "skill": "linear_equations_one_variable", "confidence": 0.85, "method": "rules|llm|unknown", "request_id": "..." }`  
`skill` is always a `shared/skills.yaml` key or `unknown` (via `normalize_skill`).
