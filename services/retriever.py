"""Hybrid retriever: dense (ChromaDB/cosine) + lexical (BM25) fused with Reciprocal Rank Fusion."""
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

import config
from services.bm25 import BM25Index
from services.vector_store import VectorStore


@dataclass
class RetrievedChunk:
    id: str
    text: str
    filename: str
    doc_id: str
    chunk_index: int
    fused_score: float = 0.0
    dense_similarity: Optional[float] = None
    dense_rank: Optional[int] = None
    bm25_score: Optional[float] = None
    bm25_rank: Optional[int] = None


@dataclass
class RetrievalResult:
    chunks: list = field(default_factory=list)
    latency_ms: float = 0.0
    timings_ms: dict = field(default_factory=dict)


class HybridRetriever:
    def __init__(self, store: VectorStore, embedder):
        self.store, self.embedder = store, embedder
        self._bm25 = {}  # user_id -> (BM25Index, {chunk_id: row})
        self._lock = threading.Lock()

    # -- index management ---------------------------------------------------
    def invalidate(self, user_id):
        with self._lock:
            self._bm25.pop(user_id, None)

    def _get_bm25(self, user_id):
        with self._lock:
            cached = self._bm25.get(user_id)
        if cached:
            return cached
        data = self.store.kb.get(where={"user_id": user_id}, include=["documents", "metadatas"])
        rows = {
            cid: {"text": doc, "metadata": meta}
            for cid, doc, meta in zip(data["ids"], data["documents"], data["metadatas"])
        }
        index = BM25Index(list(rows), [r["text"] for r in rows.values()])
        with self._lock:
            self._bm25[user_id] = (index, rows)
        return index, rows

    # -- search ---------------------------------------------------------------
    def search(self, user_id, query, top_k=None, mode="hybrid", apply_threshold=True) -> RetrievalResult:
        """mode: 'hybrid' | 'dense' | 'bm25'. Times every stage in milliseconds."""
        top_k = top_k or config.RAG_TOP_K
        t0 = time.perf_counter()
        timings = {}
        if not query.strip():
            return RetrievalResult()

        dense_rows, bm25_hits = [], []
        index, bm25_rows = self._get_bm25(user_id)  # cached after first call
        timings["bm25_index"] = (time.perf_counter() - t0) * 1000
        if len(index) == 0:
            return RetrievalResult(latency_ms=(time.perf_counter() - t0) * 1000, timings_ms=timings)

        if mode in ("hybrid", "dense"):
            t = time.perf_counter()
            qvec = self.embedder.embed_query(query, use_prefix=True)
            timings["embed"] = (time.perf_counter() - t) * 1000
            t = time.perf_counter()
            dense_rows = VectorStore.query(
                self.store.kb, qvec, {"user_id": user_id}, config.DENSE_CANDIDATES
            )
            timings["dense"] = (time.perf_counter() - t) * 1000

        if mode in ("hybrid", "bm25"):
            t = time.perf_counter()
            bm25_hits = index.search(query, config.BM25_CANDIDATES)
            timings["bm25"] = (time.perf_counter() - t) * 1000

        t = time.perf_counter()
        pool = {}

        def chunk_for(cid, text, meta):
            if cid not in pool:
                pool[cid] = RetrievedChunk(
                    id=cid, text=text, filename=meta.get("filename", "?"),
                    doc_id=meta.get("doc_id", ""), chunk_index=int(meta.get("chunk_index", 0)),
                )
            return pool[cid]

        for rank, row in enumerate(dense_rows, start=1):
            c = chunk_for(row["id"], row["text"], row["metadata"])
            c.dense_rank, c.dense_similarity = rank, row["similarity"]
            c.fused_score += config.DENSE_WEIGHT / (config.RRF_K + rank)

        for rank, (cid, score) in enumerate(bm25_hits, start=1):
            row = bm25_rows[cid]
            c = chunk_for(cid, row["text"], row["metadata"])
            c.bm25_rank, c.bm25_score = rank, score
            c.fused_score += config.BM25_WEIGHT / (config.RRF_K + rank)

        ranked = sorted(pool.values(), key=lambda c: c.fused_score, reverse=True)
        if apply_threshold:
            ranked = [c for c in ranked if self._is_relevant(c, mode)]
        timings["fuse"] = (time.perf_counter() - t) * 1000

        return RetrievalResult(
            chunks=ranked[:top_k],
            latency_ms=(time.perf_counter() - t0) * 1000,
            timings_ms={k: round(v, 2) for k, v in timings.items()},
        )

    @staticmethod
    def _is_relevant(chunk, mode):
        """Relevance gate so unrelated chat messages don't drag documents into the prompt."""
        dense_ok = chunk.dense_similarity is not None and chunk.dense_similarity >= config.MIN_SIMILARITY
        lexical_ok = chunk.bm25_rank is not None and chunk.bm25_rank <= 3
        if mode == "dense":
            return dense_ok
        if mode == "bm25":
            return lexical_ok
        return dense_ok or lexical_ok
