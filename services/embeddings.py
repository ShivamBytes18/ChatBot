"""Embedding backends. Production uses FastEmbed + BAAI/bge-small-en-v1.5 (384-dim)."""
import hashlib
import re
import threading
from collections import OrderedDict

import numpy as np

import config


class _QueryCache:
    """Tiny thread-safe LRU so repeated queries skip the embedding step entirely."""

    def __init__(self, size):
        self.size, self._data, self._lock = size, OrderedDict(), threading.Lock()

    def get(self, key):
        with self._lock:
            if key in self._data:
                self._data.move_to_end(key)
                return self._data[key]
        return None

    def put(self, key, value):
        with self._lock:
            self._data[key] = value
            self._data.move_to_end(key)
            while len(self._data) > self.size:
                self._data.popitem(last=False)


class BaseEmbedder:
    dim = config.EMBEDDING_DIM
    name = "base"

    def __init__(self, query_prefix="", cache_size=512):
        self.query_prefix = query_prefix
        self._cache = _QueryCache(cache_size)

    def _embed(self, texts):  # -> np.ndarray [n, dim]
        raise NotImplementedError

    def embed_documents(self, texts, batch_size=32):
        texts = list(texts)
        if not texts:
            return []
        out = []
        for i in range(0, len(texts), batch_size):
            out.extend(self._embed(texts[i:i + batch_size]).tolist())
        return out

    def embed_query(self, text, use_prefix=False):
        key = (use_prefix, text)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        payload = (self.query_prefix + text) if use_prefix and self.query_prefix else text
        vec = self._embed([payload])[0].tolist()
        self._cache.put(key, vec)
        return vec


class FastEmbedEmbedder(BaseEmbedder):
    name = "fastembed"

    def __init__(self, model_name=None, **kwargs):
        super().__init__(**kwargs)
        from fastembed import TextEmbedding

        self.model_name = model_name or config.EMBEDDING_MODEL
        self.model = TextEmbedding(model_name=self.model_name)
        probe = self._embed(["dimension probe"])
        if probe.shape[1] != config.EMBEDDING_DIM:
            raise ValueError(
                f"{self.model_name} returns {probe.shape[1]}-dim vectors, "
                f"expected {config.EMBEDDING_DIM}. Use a 384-dim model."
            )

    def _embed(self, texts):
        return np.asarray(list(self.model.embed(texts)), dtype=np.float32)


class HashEmbedder(BaseEmbedder):
    """Deterministic, offline, 384-dim bag-of-words embedder.

    NOT semantic - it only exists so tests and CI can run without downloading a model.
    """

    name = "hash"

    def _embed(self, texts):
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                digest = hashlib.md5(word.encode()).digest()
                idx = int.from_bytes(digest[:4], "little") % self.dim
                out[row, idx] += 1.0 if digest[4] % 2 else -1.0
            norm = np.linalg.norm(out[row])
            if norm:
                out[row] /= norm
        return out


def build_embedder(backend=None):
    backend = backend or config.EMBEDDING_BACKEND
    kwargs = {"query_prefix": config.EMBED_QUERY_PREFIX, "cache_size": config.QUERY_CACHE_SIZE}
    if backend == "hash":
        return HashEmbedder(**kwargs)
    return FastEmbedEmbedder(**kwargs)
