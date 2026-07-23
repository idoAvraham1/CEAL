"""Vector stores. Two interchangeable backends behind one interface:

  * InMemoryStore — pure-Python cosine store (default, offline, deterministic).
  * ChromaStore   — persistent ChromaDB collection (production / Docker).

Both index the same corpus ``Doc`` objects and return ``(Doc, similarity)``
pairs. Similarity is cosine in [0, 1]-ish range (higher = more relevant).
"""

from __future__ import annotations

import logging
from typing import List, Protocol, Tuple

from .corpus import Doc
from .embeddings import Embedder, cosine

log = logging.getLogger("rag.store")


class VectorStore(Protocol):
    def add(self, docs: List[Doc], vectors: List[List[float]]) -> None: ...
    def search(self, query_vec: List[float], top_k: int) -> List[Tuple[Doc, float]]: ...


class InMemoryStore:
    def __init__(self) -> None:
        self._docs: List[Doc] = []
        self._vecs: List[List[float]] = []

    def add(self, docs: List[Doc], vectors: List[List[float]]) -> None:
        self._docs.extend(docs)
        self._vecs.extend(vectors)

    def search(self, query_vec: List[float], top_k: int) -> List[Tuple[Doc, float]]:
        scored = [
            (doc, cosine(query_vec, vec))
            for doc, vec in zip(self._docs, self._vecs)
        ]
        scored.sort(key=lambda t: t[1], reverse=True)
        return scored[:top_k]


class ChromaStore:
    """Persistent ChromaDB adapter (cosine space)."""

    def __init__(self, persist_dir: str, collection: str) -> None:
        import chromadb  # lazy

        self._client = chromadb.PersistentClient(path=persist_dir)
        self._col = self._client.get_or_create_collection(
            name=collection, metadata={"hnsw:space": "cosine"}
        )
        self._by_id: dict[str, Doc] = {}

    def add(self, docs: List[Doc], vectors: List[List[float]]) -> None:
        self._by_id.update({d.id: d for d in docs})
        self._col.upsert(
            ids=[d.id for d in docs],
            embeddings=vectors,
            documents=[d.text for d in docs],
            metadatas=[
                {
                    "skill": d.skill,
                    "doc_type": d.doc_type,
                    "title": d.title,
                    "grade_min": d.grade_min,
                    "grade_max": d.grade_max,
                }
                for d in docs
            ],
        )

    def search(self, query_vec: List[float], top_k: int) -> List[Tuple[Doc, float]]:
        res = self._col.query(query_embeddings=[query_vec], n_results=top_k)
        out: List[Tuple[Doc, float]] = []
        ids = res.get("ids", [[]])[0]
        dists = res.get("distances", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        docs = res.get("documents", [[]])[0]
        for i, doc_id in enumerate(ids):
            meta = metas[i] or {}
            doc = self._by_id.get(doc_id) or Doc(
                id=doc_id,
                skill=meta.get("skill", "unknown"),
                doc_type=meta.get("doc_type", "playbook"),
                title=meta.get("title", doc_id),
                text=docs[i],
                grade_min=int(meta.get("grade_min", 5)),
                grade_max=int(meta.get("grade_max", 9)),
            )
            # cosine distance -> similarity
            out.append((doc, 1.0 - float(dists[i])))
        return out


def build_store(
    kind: str,
    docs: List[Doc],
    embedder: Embedder,
    *,
    chroma_dir: str = "",
    chroma_collection: str = "",
) -> VectorStore:
    """Build a store, embed the corpus, and index it."""
    vectors = embedder.embed([d.embed_text() for d in docs])
    if kind == "chroma":
        try:
            store: VectorStore = ChromaStore(chroma_dir, chroma_collection)
            store.add(docs, vectors)
            return store
        except Exception as exc:  # pragma: no cover - offline / missing chroma
            log.warning("Chroma unavailable (%s); using InMemoryStore", exc)
    store = InMemoryStore()
    store.add(docs, vectors)
    return store
