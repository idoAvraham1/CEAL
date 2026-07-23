# CEAL monitoring (placeholder)

> Status: **deferred**. Vendor/product TBD — the user will provide the repo.
> This is a placeholder so wiring does not block implementation.

## Reserved seams (already in the contracts)

- Every request/response model carries an optional `request_id`.
- Session also threads `session_id`.
- n8n webhook should generate a `request_id` and pass it to every HTTP node.

## When the monitoring tool is chosen

1. Add the SDK to `services/rag` and `services/session` (optionally guardrails).
2. Propagate `request_id` / `session_id` as trace/span attributes.
3. Trace spans around:
   - RAG retrieval (query, top_k, scores, chosen chunks)
   - Session generation (each LangGraph node; hint/twin/answer LLM calls)
   - Guardrails judge calls (input + output)
4. Do **not** change any service contract to add monitoring.

## Candidate shape (illustrative only)

- LLM/trace observability: e.g. Langfuse / Arize Phoenix / OpenLLMetry.
- App metrics/logs: structured JSON logs already emitted with `request_id`.
