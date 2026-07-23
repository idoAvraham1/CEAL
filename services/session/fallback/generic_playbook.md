# Generic K-9 math coaching playbook (ungrounded fallback)

Used when RAG returns no relevant context (empty chunks or score below the
threshold). The session still returns a full session: 3 progressive hints,
practice twins, and a parent-only answer — just without skill-specific grounding
from the corpus. `grounding` is set to `generic_fallback` and `rag_hit` to
false.

## Universal hint ladder (works for most K-9 problems)

- **Level 1 — Understand:** Restate what the problem is asking in your own
  words. Identify what is given and what you need to find. Name the operation or
  idea involved.
- **Level 2 — Plan:** Recall the relevant rule or formula. Break the problem into
  smaller steps. If there was a prior attempt, look for the step where it went
  wrong (a sign error, a wrong operation, a units mix-up).
- **Level 3 — Do one step:** Set up the first concrete step (write the equation,
  convert the percent, line up the fractions) and let the student carry it out.
  Prompt a reasonableness check at the end. Never state the final answer.

## General misconceptions to watch for

- Applying an operation to only one side of an equation.
- Confusing perimeter with area, or radius with diameter.
- Forgetting order of operations, or reading strictly left to right.
- Adding fractions without a common denominator.
- Sign mistakes with negative numbers.
- Forgetting units, or using linear units where squared units are needed.

## Coaching tone

Encouraging and Socratic. Ask a guiding question rather than telling. Keep the
final answer for the parent view only.
