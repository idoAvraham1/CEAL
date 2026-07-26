"""CEAL RAG evaluation runner.

    cd services/rag && python -m evals.run_ragas

Computes the living gates from docs/rag-corpus.md:

  * retrieval hit-rate@3   >= 0.80
  * context relevance      >= 0.70   (share of top-k chunks matching the skill)
  * faithfulness           >= 0.75   (Ragas; only when an LLM is configured)
  * wrong-niche-playbook rate on distractors <= ~0.20

Faithfulness uses the Ragas library when `ragas` is installed AND an LLM is
configured via shared/llm.py; otherwise it is reported as N/A (skipped) so the
retrieval gates still run fully offline (e.g. with RAG_EMBEDDER=hashing).

Writes a markdown report to evals/reports/ and exits non-zero if any active
gate fails, so it can be wired into CI / `make ragas`.
"""

from __future__ import annotations

import datetime as _dt
import os
import sys
from pathlib import Path
from typing import List

import yaml

# Make `shared` (repo root) and `app` (service root) importable when run via
# `python -m evals.run_ragas` from services/rag.
_SERVICE_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _SERVICE_ROOT.parents[1]
for p in (str(_REPO_ROOT), str(_SERVICE_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.classifier import classify_skill  # noqa: E402
from app.config import settings  # noqa: E402
from app.retriever import Retriever  # noqa: E402
from shared.llm import llm_configured  # noqa: E402

TOP_K = 3
GATES = {
    "hit_rate_at_3": 0.80,
    "context_relevance": 0.70,
    "classify_accuracy": 0.80,
    "faithfulness": 0.75,
    "wrong_niche_rate_max": 0.20,
}


def _load_golden() -> dict:
    with open(_SERVICE_ROOT / "evals" / "golden_set.yaml", "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _evaluate_retrieval(retriever: Retriever, golden: dict) -> dict:
    hits = 0
    relevance_scores: List[float] = []
    rows = []
    for item in golden["queries"]:
        ctx = retriever.query(item["query"], skill=None, top_k=TOP_K)
        doc_ids = [c.doc_id for c in ctx.chunks]
        skills = [c.skill for c in ctx.chunks]
        relevant = set(item["relevant_doc_ids"])
        hit = any(d in relevant for d in doc_ids)
        hits += int(hit)
        rel = sum(1 for s in skills if s == item["expected_skill"]) / max(len(skills), 1)
        relevance_scores.append(rel)
        rows.append((item["query"], item["expected_skill"], hit, round(rel, 2),
                     round(ctx.score, 3), doc_ids))

    n = len(golden["queries"])
    return {
        "n": n,
        "hit_rate_at_3": hits / n,
        "context_relevance": sum(relevance_scores) / n,
        "rows": rows,
    }


def _evaluate_classification(golden: dict) -> dict:
    """Skill-classification accuracy on the golden queries.

    Runs the same classifier the pipeline uses (rules + optional LLM). Offline
    (no LLM configured) it exercises the deterministic scoring rules, so a
    classifier regression like the geometry-vs-percent bug fails the gate.
    """
    correct = 0
    rows = []
    for item in golden["queries"]:
        got = classify_skill(item["query"]).skill
        expected = item["expected_skill"]
        hit = got == expected
        correct += int(hit)
        rows.append((item["query"], expected, got, hit))
    n = max(len(golden["queries"]), 1)
    return {"n": n, "classify_accuracy": correct / n, "rows": rows}


def _evaluate_distractors(retriever: Retriever, golden: dict) -> dict:
    wrong = 0
    rows = []
    for q in golden.get("distractors", []):
        ctx = retriever.query(q, skill=None, top_k=TOP_K)
        # A "wrong niche playbook" = a confident (>= threshold) match to a
        # specific skill for an off-topic query.
        confident = ctx.score >= settings.score_threshold
        wrong += int(confident)
        rows.append((q, round(ctx.score, 3), confident))
    n = max(len(golden.get("distractors", [])), 1)
    return {"n": n, "wrong_niche_rate": wrong / n, "rows": rows}


def _evaluate_faithfulness(retriever: Retriever, golden: dict):
    """Ragas faithfulness on a grounded summary path (LLM required)."""
    if not llm_configured():
        return None, "skipped (no LLM configured)"
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import faithfulness
        from langchain_core.messages import HumanMessage
        from shared.llm import get_chat_model
    except Exception as exc:  # pragma: no cover
        return None, f"skipped (ragas unavailable: {exc})"

    try:  # pragma: no cover - only runs with network + LLM
        model = get_chat_model(temperature=0.0)
        questions, answers, contexts = [], [], []
        for item in golden["queries"][:6]:  # keep cost bounded
            ctx = retriever.query(item["query"], top_k=TOP_K)
            chunk_texts = [c.text for c in ctx.chunks]
            prompt = (
                "Using ONLY the following coaching notes, write a 2-sentence "
                "grounded teaching summary (no final answers):\n\n"
                + "\n".join(chunk_texts)
                + f"\n\nStudent problem: {item['query']}"
            )
            summary = model.invoke([HumanMessage(content=prompt)]).content
            questions.append(item["query"])
            answers.append(summary)
            contexts.append(chunk_texts)
        ds = Dataset.from_dict(
            {"question": questions, "answer": answers, "contexts": contexts}
        )
        result = evaluate(ds, metrics=[faithfulness])
        return float(result["faithfulness"]), "ragas"
    except Exception as exc:  # pragma: no cover
        return None, f"skipped (ragas error: {exc})"


def _fmt_gate(name: str, value, gate: float, higher_better: bool = True) -> str:
    if value is None:
        return f"| {name} | N/A | {gate} | SKIP |"
    ok = value >= gate if higher_better else value <= gate
    return f"| {name} | {value:.3f} | {gate} | {'PASS' if ok else 'FAIL'} |"


def main() -> int:
    retriever = Retriever(settings)
    golden = _load_golden()

    ret = _evaluate_retrieval(retriever, golden)
    cls = _evaluate_classification(golden)
    dis = _evaluate_distractors(retriever, golden)
    faith, faith_note = _evaluate_faithfulness(retriever, golden)

    embedder = type(retriever.embedder).__name__
    store = type(retriever.store).__name__

    lines: List[str] = []
    lines.append(f"# CEAL RAG eval report")
    lines.append("")
    lines.append(f"- generated: {_dt.datetime.now().isoformat(timespec='seconds')}")
    lines.append(f"- embedder: {embedder} (dim {retriever.embedder.dim})")
    lines.append(f"- store: {store}")
    lines.append(f"- corpus docs: {len(retriever.docs)}")
    lines.append(f"- golden queries: {ret['n']}, distractors: {dis['n']}")
    lines.append(f"- faithfulness: {faith_note}")
    lines.append("")
    lines.append("## Gates")
    lines.append("")
    lines.append("| metric | value | gate | result |")
    lines.append("|---|---|---|---|")
    lines.append(_fmt_gate("hit_rate_at_3", ret["hit_rate_at_3"], GATES["hit_rate_at_3"]))
    lines.append(_fmt_gate("context_relevance", ret["context_relevance"], GATES["context_relevance"]))
    lines.append(_fmt_gate("classify_accuracy", cls["classify_accuracy"], GATES["classify_accuracy"]))
    lines.append(_fmt_gate("faithfulness", faith, GATES["faithfulness"]))
    lines.append(_fmt_gate("wrong_niche_rate", dis["wrong_niche_rate"],
                           GATES["wrong_niche_rate_max"], higher_better=False))
    lines.append("")
    lines.append("## Per-query retrieval (top-3)")
    lines.append("")
    lines.append("| query | expected skill | hit | relevance | score | top doc ids |")
    lines.append("|---|---|---|---|---|---|")
    for q, sk, hit, rel, sc, ids in ret["rows"]:
        lines.append(f"| {q} | {sk} | {'Y' if hit else 'N'} | {rel} | {sc} | {', '.join(ids)} |")
    lines.append("")
    lines.append("## Skill classification")
    lines.append("")
    lines.append("| query | expected | got | correct? |")
    lines.append("|---|---|---|---|")
    for q, expected, got, hit in cls["rows"]:
        lines.append(f"| {q} | {expected} | {got} | {'Y' if hit else 'N'} |")
    lines.append("")
    lines.append("## Distractors")
    lines.append("")
    lines.append("| query | score | wrong niche? |")
    lines.append("|---|---|---|")
    for q, sc, wrong in dis["rows"]:
        lines.append(f"| {q} | {sc} | {'Y' if wrong else 'N'} |")
    report = "\n".join(lines) + "\n"

    reports_dir = _SERVICE_ROOT / "evals" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    (reports_dir / f"report_{stamp}.md").write_text(report, encoding="utf-8")
    print(report)

    # Active gates (faithfulness only when it actually ran).
    failed = []
    if ret["hit_rate_at_3"] < GATES["hit_rate_at_3"]:
        failed.append("hit_rate_at_3")
    if ret["context_relevance"] < GATES["context_relevance"]:
        failed.append("context_relevance")
    if cls["classify_accuracy"] < GATES["classify_accuracy"]:
        failed.append("classify_accuracy")
    if dis["wrong_niche_rate"] > GATES["wrong_niche_rate_max"]:
        failed.append("wrong_niche_rate")
    if faith is not None and faith < GATES["faithfulness"]:
        failed.append("faithfulness")

    if failed:
        print(f"\nGATES FAILED: {failed}")
        return 1
    print("\nAll active gates PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
