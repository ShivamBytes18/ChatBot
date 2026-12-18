"""ChromaDB wrapper: three cosine-space collections (documents, chat memory, user facts)."""
import chromadb
from chromadb.config import Settings

import config


class VectorStore:
    def __init__(self, persist_dir=None):
        self.client = chromadb.PersistentClient(
            path=persist_dir or config.CHROMA_DIR,
            settings=Settings(anonymized_telemetry=False),
        )
        cosine = {"hnsw:space": "cosine"}
        self.kb = self.client.get_or_create_collection(config.KB_COLLECTION, metadata=cosine)
        self.memory = self.client.get_or_create_collection(config.MEMORY_COLLECTION, metadata=cosine)
        self.facts = self.client.get_or_create_collection(config.FACTS_COLLECTION, metadata=cosine)

    @staticmethod
    def query(collection, embedding, where, n_results):
        """Safe query: never asks for more results than exist, returns flat lists."""
        try:
            total = collection.count()
            if total == 0:
                return []
            res = collection.query(
                query_embeddings=[embedding],
                n_results=min(n_results, total),
                where=where,
                include=["documents", "metadatas", "distances"],
            )
        except Exception:
            return []
        rows = []
        for cid, doc, meta, dist in zip(
            res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]
        ):
            rows.append({"id": cid, "text": doc, "metadata": meta or {}, "similarity": 1.0 - float(dist)})
        return rows
