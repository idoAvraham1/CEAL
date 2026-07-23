# CEAL RAG eval report (sample)

Committed sample so the gate format is visible; live reports are gitignored.
Generated with the OFFLINE hashing embedder (RAG_EMBEDDER=hashing) — the
production HF embedder (all-MiniLM-L6-v2) scores higher and better-separated.

- embedder: HashingEmbedder (dim 4096)
- store: InMemoryStore
- corpus docs: 45
- golden queries: 15, distractors: 5
- faithfulness: skipped (no LLM configured)

## Gates

| metric | value | gate | result |
|---|---|---|---|
| hit_rate_at_3 | 0.933 | 0.8 | PASS |
| context_relevance | 0.733 | 0.7 | PASS |
| faithfulness | N/A | 0.75 | SKIP |
| wrong_niche_rate | 0.000 | 0.2 | PASS |

Run it yourself:

```bash
cd services/rag && PYTHONPATH=../.. RAG_EMBEDDER=hashing python -m evals.run_ragas
# production: set RAG_EMBEDDER=hf and configure an LLM to include faithfulness
```
