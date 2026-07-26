"""Retriever: corpus + embedder + store, returning a RagContext.

Applies a small boost when a chunk's skill matches the (normalized) query skill,
optionally a soft grade boost when ``student_grade`` is provided, computes an
aggregate relevance score, and infers the skill for the context.
The rag_hit / fallback decision is made downstream (n8n/session) using
``score`` vs the threshold — the retriever just reports.
"""

from __future__ import annotations

import logging
from collections import Counter
from typing import List, Optional

from shared.schemas import RagChunk, RagContext
from shared.skills import UNKNOWN_SKILL, normalize_skill

from .config import Settings
from .corpus import load_corpus
from .embeddings import get_embedder
from .store import build_store
from .textnorm import clean_problem_text

log = logging.getLogger("rag.retriever")


def _grade_boost(
    student_grade: Optional[int],
    doc_grade_min: int,
    doc_grade_max: int,
    same_boost: float,
    adjacent_boost: float,
) -> float:
    """Soft boost: same band > adjacent (±1) > none. Never filters out docs."""
    if student_grade is None:
        return 0.0
    if doc_grade_min <= student_grade <= doc_grade_max:
        return same_boost
    # Adjacent if student is within 1 of the doc's band edges.
    if abs(student_grade - doc_grade_min) <= 1 or abs(student_grade - doc_grade_max) <= 1:
        return adjacent_boost
    # Also treat "just outside" the closed interval as adjacent when grade is
    # one below min or one above max (covered by abs to edges above).
    return 0.0


class Retriever:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.docs = load_corpus(settings.corpus_dir)
        self.embedder = get_embedder(
            settings.embedder, settings.embedding_model, settings.hashing_dim
        )
        self.store = build_store(
            settings.store,
            self.docs,
            self.embedder,
            chroma_dir=settings.chroma_dir,
            chroma_collection=settings.chroma_collection,
        )
        log.info(
            "retriever ready: %d docs, embedder=%s dim=%d, store=%s",
            len(self.docs), type(self.embedder).__name__, self.embedder.dim,
            type(self.store).__name__,
        )

    def query(
        self,
        problem_text: str,
        skill: Optional[str] = None,
        top_k: Optional[int] = None,
        student_grade: Optional[int] = None,
        skill_confidence: Optional[float] = None,
    ) -> RagContext:
        k = top_k or self.settings.default_top_k
        norm_skill = normalize_skill(skill) if skill else UNKNOWN_SKILL

        # Only trust the passed skill (boost it, echo it) when we either have no
        # confidence signal (legacy callers) or the confidence clears the bar.
        # A low-confidence skill is ignored so it can't poison retrieval.
        trust_skill = norm_skill != UNKNOWN_SKILL and (
            skill_confidence is None or skill_confidence >= self.settings.skill_conf_min
        )

        # Clean noisy / OCR'd text so the embedder isn't distracted by
        # watermarks and stray symbols.
        cleaned = clean_problem_text(problem_text) or problem_text

        # Retrieve a wider pool, then re-rank with skill + optional grade boost.
        pool = self.store.search(self.embedder.embed([cleaned])[0], max(k * 3, k))

        boosted = []
        for doc, base in pool:
            score = base
            if trust_skill and doc.skill == norm_skill:
                score = min(1.0, score + self.settings.skill_match_boost)
            score = min(
                1.0,
                score
                + _grade_boost(
                    student_grade,
                    doc.grade_min,
                    doc.grade_max,
                    self.settings.grade_match_boost,
                    self.settings.grade_adjacent_boost,
                ),
            )
            boosted.append((doc, score))
        boosted.sort(key=lambda t: t[1], reverse=True)
        top = boosted[:k]

        chunks: List[RagChunk] = [
            RagChunk(
                doc_id=doc.id,
                text=doc.text,
                skill=doc.skill,
                doc_type=doc.doc_type,
                score=round(score, 4),
            )
            for doc, score in top
        ]
        agg_score = round(top[0][1], 4) if top else 0.0
        # A low-confidence skill is not echoed; infer from the retrieved chunks.
        effective_skill = norm_skill if trust_skill else UNKNOWN_SKILL
        inferred_skill = self._infer_skill(effective_skill, top)

        return RagContext(chunks=chunks, score=agg_score, skill=inferred_skill)

    def _infer_skill(self, norm_skill: str, top) -> Optional[str]:
        # Prefer an explicit, valid query skill; else the majority skill among
        # confidently-retrieved chunks.
        if norm_skill != UNKNOWN_SKILL:
            return norm_skill
        if not top:
            return None
        confident = [doc.skill for doc, score in top if score >= self.settings.score_threshold]
        if not confident:
            return None
        return Counter(confident).most_common(1)[0][0]
