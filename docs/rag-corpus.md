# CEAL RAG corpus & Ragas gates

> Status: **implemented** (grades 5–9 Israeli primary scope + grade soft re-rank).
> Corpus + retriever + eval runner live in `services/rag/`.

## Corpus design

- Location: `services/rag/corpus/*.yaml` (committed, deterministic).
- Every doc is tagged with a canonical key from `shared/skills.yaml`; the loader
  (`app/corpus.py`) rejects unknown skills / doc types / duplicate ids at
  startup.
- Each doc carries `grade_min` / `grade_max` (explicit in YAML, or defaulted
  from the skill’s grade range in `skills.yaml`). Stored in Chroma metadata and
  used for soft re-ranking only.
- Doc types:
  - `playbook` — how to coach a skill without spoiling (hint ladder strategy)
  - `misconception` — common student errors ("misconception cards")
  - `twin_template` — parameterized practice-twin generators
- Store: **ChromaDB** + HuggingFace sentence-transformers embeddings in
  production (`RAG_STORE=chroma`, `RAG_EMBEDDER=hf`). An in-memory cosine store
  + deterministic hashing embedder is the offline/test fallback so CI needs no
  downloads. Deterministic collection name (`ceal_corpus_v1`).

## Israeli grades 5–9 primary scope

`primary_scope: true` in `shared/skills.yaml` marks the core coaching topics
aligned with the Israeli middle-school math program (V1 English keys). Canonical
keys (existing names kept; curriculum labels are aliases where helpful):

| Curriculum topic | CEAL skill key |
| --- | --- |
| fractions / decimals ops | `fraction_operations`, `decimal_operations` |
| percentages basics | `percent_of_number` |
| ratio / proportion | `ratio_and_proportion` |
| area / perimeter | `perimeter_and_area` |
| directed numbers | `negative_numbers` |
| algebraic expressions | `algebraic_expressions` |
| linear equations 1 var | `linear_equations_one_variable` |
| order of operations | `order_of_operations` |
| angles / triangle properties | `angles_and_triangles` |
| similar triangles | `similar_triangles` |
| right-triangle theorems | `pythagorean_theorem` |
| powers / exponents | `exponents_and_powers` |
| square roots | `square_roots` |
| linear functions | `linear_functions_and_graphs` |
| circle geometry | `circle_geometry` |
| basic statistics | `statistics_measures` |

**Known gaps (not bugs):** taxonomy keys without `primary_scope` (e.g.
`long_division`, `gcd_lcm`, `basic_probability`, early `place_value`,
`systems_of_equations`, …) remain valid for parser/session but are secondary
for RAG “done.” Missing deep misconception/twin cards for some primary skills
is deferred baseline debt — every primary skill has ≥1 playbook.

## `POST /v1/classify-skill`

Maps problem text (typed or OCR) to a `skills.yaml` key. Hybrid: deterministic
rules first; optional LLM (`shared/llm.py`) when rules return `unknown`.
Response: `{ skill, confidence, method }` with `method` ∈ `rules|llm|unknown`.

## `POST /v1/query`

Returns cited chunks + normalized `skill` key + relevance `score`.

Optional request field `student_grade` (int): **soft re-rank boost** only
(same-grade docs boosted more than adjacent ±1; others still eligible). Omitting
it preserves prior behavior. Unknown / distractor / low-score queries return low
score so n8n + session take `generic_fallback` (session never calls RAG; empty
or weak `rag_context` does not error).

## Ragas evaluation (living gates)

Runner: `cd services/rag && python -m evals.run_ragas`. Golden set covers every
`primary_scope` skill (≥1 query) plus a few secondary regression queries.
Reports written to `services/rag/evals/reports/` (gitignored except a sample).

**Provisional pass thresholds** (may move ±0.05 after baseline; final numbers
recorded here):

| Metric | Gate |
| --- | --- |
| retrieval hit-rate@3 | ≥ 0.80 |
| context relevance | ≥ 0.70 |
| faithfulness (when summary-from-context evaluated) | ≥ 0.75 |
| wrong niche playbook on distractor queries | ≤ ~20% |

Baseline results (offline hashing embedder): see
`services/rag/evals/reports/sample_report.md`. Re-run with `RAG_EMBEDDER=hf` and
a configured LLM to record faithfulness before final submission.

## RAG “done” gate

All five must hold:

1. **`shared/skills.yaml` exists** and defines scope (`primary_scope` +
   `grade_min` / `grade_max` for Israeli 5–9 core topics).
2. **Every primary-scope skill has ≥1 playbook** in `corpus/playbooks.yaml`.
3. **Grade-aware re-ranking** is implemented (`student_grade` soft boost; no
   hard filter).
4. **Golden eval set** covers all primary-scope skills and meets the documented
   thresholds above.
5. **Out-of-scope / low-relevance queries** gracefully yield low score / weak
   chunks so session uses `generic_fallback` — they must not error.
