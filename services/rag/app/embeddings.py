"""Embedders. Two interchangeable backends behind one interface:

  * HFEmbedder     — sentence-transformers (production / Docker; quality).
  * HashingEmbedder — deterministic hashed bag-of-words (offline, no downloads;
                      used for tests/CI and as a graceful fallback).

Both return L2-normalized ``list[float]`` vectors so cosine similarity is just a
dot product. No numpy dependency (keeps the offline test path light).
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
from typing import List, Protocol

log = logging.getLogger("rag.embeddings")

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Function words that carry no topic signal — dropped so math-term overlap
# dominates the lexical (hashing) similarity and off-topic queries don't match
# via shared stopwords.
_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "of", "to", "for", "and",
    "or", "in", "on", "at", "with", "this", "that", "it", "as", "by", "from",
    "what", "which", "who", "whom", "how", "do", "does", "did", "i", "my", "me",
    "you", "your", "we", "us", "can", "could", "would", "should", "will", "so",
    "if", "then", "than", "there", "here", "about", "into", "out", "up", "down",
    "please", "help", "find", "get",
}

# Expand common math symbols to words so lexical matching survives symbol-only
# phrasings like "20% of 80". Harmless (mildly helpful) for the HF path too.
_SYMBOL_MAP = {
    "%": " percent ",
    "×": " times ",
    "÷": " divided ",
    "=": " equals ",
    "+": " plus ",
    "√": " square root ",
    "π": " pi ",
}


def _normalize(text: str) -> str:
    text = text.lower()
    for sym, word in _SYMBOL_MAP.items():
        text = text.replace(sym, word)
    return text


def _tokens(text: str) -> List[str]:
    return [t for t in _TOKEN_RE.findall(_normalize(text)) if t not in _STOPWORDS]


def _l2_normalize(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0:
        return vec
    return [v / norm for v in vec]


class Embedder(Protocol):
    dim: int

    def embed(self, texts: List[str]) -> List[List[float]]:  # pragma: no cover
        ...


class HashingEmbedder:
    """Deterministic, dependency-free lexical embedder.

    Hashes each token into a fixed number of buckets with term-frequency
    weighting, then L2-normalizes. Captures lexical overlap well enough to make
    retrieval and hit@k meaningful without downloading a model.
    """

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def _bucket(self, token: str) -> int:
        h = hashlib.md5(token.encode("utf-8")).hexdigest()
        return int(h, 16) % self.dim

    def embed(self, texts: List[str]) -> List[List[float]]:
        out: List[List[float]] = []
        for text in texts:
            vec = [0.0] * self.dim
            for tok in _tokens(text):
                vec[self._bucket(tok)] += 1.0
            out.append(_l2_normalize(vec))
        return out


class HFEmbedder:
    """sentence-transformers backend (lazy import)."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer  # lazy

        self._model = SentenceTransformer(model_name)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def embed(self, texts: List[str]) -> List[List[float]]:
        vecs = self._model.encode(texts, normalize_embeddings=True)
        return [list(map(float, v)) for v in vecs]


def get_embedder(backend: str, model_name: str, hashing_dim: int) -> Embedder:
    if backend == "hf":
        try:
            return HFEmbedder(model_name)
        except Exception as exc:  # pragma: no cover - offline / missing deps
            log.warning("HF embedder unavailable (%s); using HashingEmbedder", exc)
            return HashingEmbedder(hashing_dim)
    return HashingEmbedder(hashing_dim)


def cosine(a: List[float], b: List[float]) -> float:
    # vectors are pre-normalized -> dot product == cosine similarity
    return sum(x * y for x, y in zip(a, b))
