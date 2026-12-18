from services.bm25 import BM25Index, tokenize
from services.documents import index_chunks

A = "alice"
B = "bob"


def _index(svc, user, name, chunks):
    index_chunks(svc.store, svc.embedder, user, name, name, chunks)
    svc.retriever.invalidate(user)


def test_bm25_ranks_exact_term_first_and_stems():
    idx = BM25Index(["a", "b", "c"], [
        "chroma stores embeddings on disk", "bcrypt hashes passwords", "streamlit builds web apps"])
    assert idx.search("embedding")[0][0] == "a"
    assert idx.search("password hashing")[0][0] == "b"
    assert idx.search("zzzz") == []


def test_stopwords_removed():
    assert tokenize("What is the purpose of this?") == [tokenize("purpose")[0]]


def test_hybrid_search_finds_right_chunk_and_reports_timings(svc, make_user):
    u = make_user("alice")
    _index(svc, u, "db.md", ["ChromaDB persistent client stores vectors on disk",
                             "SQLAlchemy engine pool_pre_ping checks connections"])
    _index(svc, u, "sec.md", ["bcrypt salts and hashes passwords with a cost factor"])
    res = svc.retriever.search(u, "how does bcrypt hash passwords")
    assert res.chunks[0].filename == "sec.md"
    assert res.latency_ms > 0 and {"embed", "dense", "bm25", "fuse"} <= set(res.timings_ms)
    assert res.chunks[0].dense_rank is not None and res.chunks[0].bm25_rank is not None


def test_rrf_rewards_agreement_between_retrievers(svc, make_user):
    u = make_user("alice")
    _index(svc, u, "x.md", ["alpha beta gamma delta", "reciprocal rank fusion combines rankings", "unrelated text"])
    res = svc.retriever.search(u, "reciprocal rank fusion", apply_threshold=False)
    assert res.chunks[0].text.startswith("reciprocal rank fusion")
    both = res.chunks[0]
    assert both.fused_score > max(c.fused_score for c in res.chunks[1:])


def test_users_cannot_see_each_others_documents(svc, make_user):
    a, b = make_user("alice"), make_user("bob")
    _index(svc, a, "secret.md", ["alice private payroll spreadsheet numbers"])
    assert svc.retriever.search(b, "payroll spreadsheet").chunks == []
    assert len(svc.retriever.search(a, "payroll spreadsheet").chunks) == 1


def test_irrelevant_query_returns_nothing_with_threshold(svc, make_user):
    u = make_user("alice")
    _index(svc, u, "x.md", ["chromadb stores embeddings"])
    assert svc.retriever.search(u, "tell me a joke about penguins").chunks == []


def test_empty_knowledge_base_and_blank_query(svc, make_user):
    u = make_user("alice")
    assert svc.retriever.search(u, "anything").chunks == []
    assert svc.retriever.search(u, "   ").chunks == []


def test_query_embedding_is_cached(svc):
    first = svc.embedder.embed_query("hello world")
    assert svc.embedder.embed_query("hello world") is first
    assert len(first) == 384
