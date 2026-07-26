"""RAG runtime config (env-driven)."""

from __future__ import annotations

import os
from pathlib import Path


class Settings:
    service_name: str = "rag"
    port: int = int(os.getenv("PORT", "8003"))

    # Corpus location (YAML files). Defaults to ../corpus relative to this file.
    corpus_dir: str = os.getenv(
        "CORPUS_DIR", str(Path(__file__).resolve().parents[1] / "corpus")
    )

    # Embedding backend: "hf" (sentence-transformers, production/Docker) or
    # "hashing" (deterministic, offline, no downloads — used for tests/CI).
    embedder: str = os.getenv("RAG_EMBEDDER", "hf")
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    hashing_dim: int = int(os.getenv("RAG_HASHING_DIM", "4096"))

    # Vector store: "chroma" (persistent ChromaDB, production) or "memory"
    # (in-process cosine store, default/offline).
    store: str = os.getenv("RAG_STORE", "memory")
    chroma_dir: str = os.getenv("CHROMA_DIR", str(Path(__file__).resolve().parents[1] / ".chroma"))
    chroma_collection: str = os.getenv("CHROMA_COLLECTION", "ceal_corpus_v1")

    # Retrieval
    default_top_k: int = int(os.getenv("RAG_TOP_K", "4"))
    # Below this aggregate score, n8n/session take the generic_fallback path.
    score_threshold: float = float(os.getenv("RAG_SCORE_THRESHOLD", "0.30"))
    # Extra weight when a chunk's skill matches the (normalized) query skill.
    skill_match_boost: float = float(os.getenv("RAG_SKILL_BOOST", "0.15"))
    # Minimum classifier confidence required to trust the passed skill (apply
    # the boost / echo it). Below this, retrieval is content-driven and the
    # context skill is inferred from the retrieved chunks. Only enforced when a
    # skill_confidence is actually supplied by the caller.
    skill_conf_min: float = float(os.getenv("RAG_SKILL_CONF_MIN", "0.6"))
    # Soft grade re-ranking (not a hard filter). Same-grade docs get the full
    # boost; adjacent (±1) get half; others unchanged but still eligible.
    grade_match_boost: float = float(os.getenv("RAG_GRADE_BOOST", "0.10"))
    grade_adjacent_boost: float = float(os.getenv("RAG_GRADE_ADJACENT_BOOST", "0.05"))


settings = Settings()
