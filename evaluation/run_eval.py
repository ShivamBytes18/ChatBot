"""Measure retrieval precision and latency of the hybrid RAG pipeline.

    python -m evaluation.run_eval                      # real bge-small-en-v1.5 embeddings
    python -m evaluation.run_eval --embedder hash      # offline smoke test (NOT semantic)
    python -m evaluation.run_eval --docs-dir my_docs --queries my_queries.json

Query file format: [{"query": "...", "doc": "file.md", "evidence": ["lowercase phrase", ...]}]
A retrieved chunk is RELEVANT when it comes from `doc` and contains any evidence phrase.

Reported metrics
  Hit@k        % of queries with at least one relevant chunk in the top k  ("retrieval precision")
  Precision@k  average share of the top-k chunks that are relevant
  MRR          mean reciprocal rank of the first relevant chunk
  Latency      end-to-end retrieval (query embedding + dense + BM25 + fusion), uncached queries
"""
import argparse
import json
import os
import re
import statistics
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
from services.chunking import chunk_text  # noqa: E402
from services.documents import index_chunks  # noqa: E402
from services.embeddings import build_embedder  # noqa: E402
from services.retriever import HybridRetriever  # noqa: E402
from services.vector_store import VectorStore  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
EVAL_USER = "eval-user"


def norm(text):
    return re.sub(r"\s+", " ", text.lower())


def is_relevant(chunk, query):
    return chunk.filename == query["doc"] and any(norm(e) in norm(chunk.text) for e in query["evidence"])


def percentile(values, pct):
    values = sorted(values)
    idx = min(len(values) - 1, max(0, int(round(pct / 100 * len(values) + 0.5)) - 1))
    return values[idx]


def build_index(docs_dir, embedder, store):
    total = 0
    for name in sorted(os.listdir(docs_dir)):
        if not name.lower().endswith((".md", ".txt")):
            continue
        text = open(os.path.join(docs_dir, name), encoding="utf-8").read()
        chunks = chunk_text(text, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        index_chunks(store, embedder, EVAL_USER, name, name, chunks)
        total += len(chunks)
    return total


def evaluate_mode(retriever, queries, mode, k):
    hits = {1: 0, 3: 0, 5: 0}
    precision_sum, rr_sum, latencies, misses = 0.0, 0.0, [], []
    for q in queries:
        res = retriever.search(EVAL_USER, q["query"], top_k=max(k, 5), mode=mode, apply_threshold=False)
        latencies.append(res.latency_ms)
        flags = [is_relevant(c, q) for c in res.chunks]
        for cut in hits:
            hits[cut] += any(flags[:cut])
        top_k = flags[:k]
        precision_sum += sum(top_k) / max(len(top_k), 1)
        first = next((i for i, f in enumerate(flags, 1) if f), None)
        rr_sum += 1 / first if first else 0
        if not any(flags[:k]):
            misses.append({"id": q["id"], "query": q["query"], "expected_doc": q["doc"],
                           "got": [f"{c.filename}#{c.chunk_index}" for c in res.chunks[:k]]})
    n = len(queries)
    return {
        "mode": mode,
        "hit@1": hits[1] / n, "hit@3": hits[3] / n, "hit@5": hits[5] / n,
        f"precision@{k}": precision_sum / n,
        "mrr": rr_sum / n,
        "latency_ms": {
            "mean": statistics.mean(latencies), "p50": percentile(latencies, 50),
            "p95": percentile(latencies, 95), "max": max(latencies),
        },
        "misses": misses,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--docs-dir", default=os.path.join(HERE, "sample_docs"))
    ap.add_argument("--queries", default=os.path.join(HERE, "test_queries.json"))
    ap.add_argument("--embedder", default=None, help="fastembed (default) or hash")
    ap.add_argument("--k", type=int, default=3, help="k used for Hit@k / Precision@k targets")
    ap.add_argument("--target-precision", type=float, default=0.90)
    ap.add_argument("--target-latency-ms", type=float, default=float(config.LATENCY_BUDGET_MS))
    args = ap.parse_args()

    queries = json.load(open(args.queries, encoding="utf-8"))
    embedder = build_embedder(args.embedder)
    print(f"Embedder: {embedder.name}  | dim={embedder.dim} | chunk={config.CHUNK_SIZE}/{config.CHUNK_OVERLAP} tokens")

    with tempfile.TemporaryDirectory() as tmp:
        store = VectorStore(tmp)
        n_chunks = build_index(args.docs_dir, embedder, store)
        retriever = HybridRetriever(store, embedder)
        retriever.search(EVAL_USER, "warm up the model and the index", mode="hybrid")  # warm-up
        print(f"Indexed {n_chunks} chunks | {len(queries)} test queries\n")

        # corpus sanity check: every query must be answerable from some chunk
        bad = []
        all_rows = store.kb.get(where={"user_id": EVAL_USER}, include=["documents", "metadatas"])
        for q in queries:
            if not any(m["filename"] == q["doc"] and any(norm(e) in norm(d) for e in q["evidence"])
                       for d, m in zip(all_rows["documents"], all_rows["metadatas"])):
                bad.append(q["id"])
        if bad:
            print(f"WARNING: no chunk contains the evidence for query ids {bad}\n")

        results = [evaluate_mode(retriever, queries, mode, args.k) for mode in ("bm25", "dense", "hybrid")]

    k = args.k
    print(f"{'mode':<8}{'Hit@1':>8}{'Hit@3':>8}{'Hit@5':>8}{'P@'+str(k):>8}{'MRR':>8}{'p50 ms':>9}{'p95 ms':>9}")
    for r in results:
        print(f"{r['mode']:<8}{r['hit@1']:>8.1%}{r['hit@3']:>8.1%}{r['hit@5']:>8.1%}"
              f"{r[f'precision@{k}']:>8.1%}{r['mrr']:>8.3f}{r['latency_ms']['p50']:>9.1f}{r['latency_ms']['p95']:>9.1f}")

    hybrid = results[2]
    hit_k = hybrid[f"hit@{k}"] if f"hit@{k}" in hybrid else hybrid["hit@3"]
    ok_prec = hit_k >= args.target_precision
    ok_lat = hybrid["latency_ms"]["p95"] <= args.target_latency_ms
    print(f"\nHybrid Hit@{k} {hit_k:.1%} (target >= {args.target_precision:.0%}): {'PASS' if ok_prec else 'FAIL'}")
    print(f"Hybrid p95 latency {hybrid['latency_ms']['p95']:.1f} ms (target <= {args.target_latency_ms:.0f} ms): "
          f"{'PASS' if ok_lat else 'FAIL'}")
    if embedder.name == "hash":
        print("\nNOTE: the 'hash' embedder is lexical, not semantic. Run without --embedder hash "
              "to measure the real bge-small-en-v1.5 pipeline.")
    if hybrid["misses"]:
        print(f"\nHybrid misses at k={k}:")
        for m in hybrid["misses"]:
            print(f"  #{m['id']} {m['query']}\n      expected {m['expected_doc']}, got {m['got']}")

    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    out = os.path.join(HERE, "results", "latest.json")
    json.dump({"embedder": embedder.name, "k": k, "num_queries": len(queries), "num_chunks": n_chunks,
               "results": results}, open(out, "w"), indent=2)
    print(f"\nSaved {out}")
    sys.exit(0 if (ok_prec and ok_lat) else 1)


if __name__ == "__main__":
    main()
