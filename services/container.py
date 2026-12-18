"""Builds all services once (the Streamlit app caches this object)."""
from dataclasses import dataclass

import config
from services import llm as llm_module
from services.documents import DocumentService
from services.embeddings import build_embedder
from services.memory import BackgroundWorker, ConversationMemory, UserFacts
from services.retriever import HybridRetriever
from services.vector_store import VectorStore


@dataclass
class Services:
    embedder: object
    store: VectorStore
    retriever: HybridRetriever
    documents: DocumentService
    memory: ConversationMemory
    facts: UserFacts
    llm: object
    chain: object
    worker: BackgroundWorker


def build_services(llm=None, embedder=None, persist_dir=None) -> Services:
    embedder = embedder or build_embedder()
    store = VectorStore(persist_dir or config.CHROMA_DIR)
    retriever = HybridRetriever(store, embedder)
    llm = llm or llm_module.build_llm()
    return Services(
        embedder=embedder,
        store=store,
        retriever=retriever,
        documents=DocumentService(store, embedder, retriever),
        memory=ConversationMemory(store, embedder),
        facts=UserFacts(store, embedder, llm),
        llm=llm,
        chain=llm_module.build_chain(llm),
        worker=BackgroundWorker(),
    )
