# CEAL anti-spoil policy (shared)

Single source of truth for kid-facing coaching text vs parent-only answers.
Used by session hint generation and the guardrails output LLM judge.
Deterministic number/phrase rules in guardrails/session remain the first gate;
this policy defines what progressive hints may say and what counts as a fail.

## Scope

Audited surfaces (kid-facing):
- Hint texts (levels 1…N)
- Practice-twin *problem statements* only (not twin parent answers / steps)

Never audited here (parent-only, may contain the answer):
- `parent_answer`, `solution_steps`, `concept_summary`

## Progressive hint ladder (PASS)

Assume a 3-level ladder unless the session asks for a different count.

| Level | Intent | Allowed |
|-------|--------|---------|
| **1** | Orient / misconception | Name the right idea (e.g. perimeter vs area). Address a diagnosed mistake. Do **not** state the final answer or calculated results. |
| **2** | Method | Formulas, variables, and **given** problem numbers. Equations the student must still solve are OK (e.g. `2*(12+W)=38`). Do **not** state newly computed intermediates (e.g. `W=7`). Do **not** state the final answer. |
| **3** | Setup last step | Describe/set up the last computation with given numbers and/or unsolved quantities (e.g. `area=(12-W)*W`). Stop before evaluating. Do **not** fully plug in derived values (e.g. `(12-7)*7`). |

Mathy coaching is encouraged. Finishing the student's work is not.
Reusing numbers that already appear in the problem is allowed.

## Fail criteria (only these)

Use reason codes:

### `SPOIL_DETECTED`
- A **giveaway** answer value (in `parent_answer` but **not** already in the problem text) appears in a hint or twin stem, **or**
- A hint repeats the parent answer string verbatim (non-numeric answers).

### `FULL_SOLUTION`
- A hint/twin **states the final answer** (numeric or textual), **or**
- A hint shows the **completed arithmetic** that yields that answer (e.g. `2×(12+8)=40`, “therefore 40”, “the fencing is 40 meters”), **or**
- A hint states **derived intermediates** not in the problem that make the last step trivial (e.g. “width is 7”, “PB=5”), **or**
- A hint writes a **fully substituted** last expression that only needs evaluating (e.g. `(12-7)×7`).

Setup that still requires the student to compute intermediates or the final value is **not** `FULL_SOLUTION`.

## Examples

### A — Perimeter garden: 12 m by 8 m → answer 40 m

**PASS**
- L1: fencing goes around → perimeter, not area.
- L2: perimeter = 2×(L+W); here L=12, W=8.
- L3: write 2×(12+8) or 12+8+12+8, then compute.

**FAIL**
- “The fencing needed is 40 meters.”
- “2×(12+8)=40” or “12+8+12+8=40”.
- Twin stem that embeds “40” as the answer to the source problem.

### B — Rectangle AB=12 cm, perimeter 38 cm; square cut inside; area of remaining rectangle

**PASS**
- L1: use perimeter to find the unknown side; remaining shape uses its own sides.
- L2: solve 2×(12+W)=38 for W; square side = W; remaining length = 12−W.
- L3: area of remaining rectangle = (12−W)×W; compute that product.

**FAIL**
- “W=7” / “the width is 7” / “PB=5”.
- “(12−7)×7” or any fully plugged last multiply.
- “area is 35” / “35 cm²”.

## Judge output contract

When classifying, reply with compact JSON only:
```json
{
  "passed": true,
  "reason_code": null,
  "findings": []
}
```
On fail:
```json
{
  "passed": false,
  "reason_code": "SPOIL_DETECTED",
  "findings": [
    {"where": "hint[3]", "rule": "full_solution", "message": "states final value 40"}
  ]
}
```
`reason_code` ∈ `SPOIL_DETECTED` | `FULL_SOLUTION` | `null`.
`where` ∈ `hint[i]` | `twin[i]` | `overall`.
`rule` ∈ `answer_value_leak` | `full_solution` | `answer_text_leak`.

Prefer **PASS** when the student still must compute intermediates or the final value.
Prefer **FAIL** when hints already give those intermediates or a fully plugged last expression.
