"""Central configuration. Every value can be overridden from the .env file."""
import os

from dotenv import load_dotenv

load_dotenv()


def _get(name, default, cast=str):
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    if cast is bool:
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    return cast(raw)


# ---- LLM (Groq via LangChain) ------------------------------------------
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = _get("GROQ_MODEL", "openai/gpt-oss-20b")
LLM_TEMPERATURE = _get("LLM_TEMPERATURE", 0.5, float)

# ---- Embeddings (FastEmbed) --------------------------------------------
EMBEDDING_BACKEND = _get("EMBEDDING_BACKEND", "fastembed")  # "fastembed" | "hash" (offline tests)
EMBEDDING_MODEL = _get("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
EMBEDDING_DIM = 384  # bge-small-en-v1.5 produces 384-dimensional vectors
EMBED_QUERY_PREFIX = _get("EMBED_QUERY_PREFIX", "")  # optional BGE query instruction
QUERY_CACHE_SIZE = _get("QUERY_CACHE_SIZE", 512, int)

# ---- Chunking -----------------------------------------------------------
CHUNK_SIZE = _get("CHUNK_SIZE", 500, int)        # tokens per chunk
CHUNK_OVERLAP = _get("CHUNK_OVERLAP", 50, int)   # tokens shared between chunks

# ---- Vector store -------------------------------------------------------
CHROMA_DIR = _get("CHROMA_DIR", "./chroma_db")
KB_COLLECTION = "kb_chunks"           # document chunks (RAG)
MEMORY_COLLECTION = "chat_memory"     # past conversation exchanges
FACTS_COLLECTION = "user_facts"       # durable facts about the user

# ---- Hybrid retrieval ---------------------------------------------------
RAG_TOP_K = _get("RAG_TOP_K", 4, int)
DENSE_CANDIDATES = _get("DENSE_CANDIDATES", 20, int)
BM25_CANDIDATES = _get("BM25_CANDIDATES", 20, int)
RRF_K = _get("RRF_K", 60, int)
DENSE_WEIGHT = _get("DENSE_WEIGHT", 1.0, float)
BM25_WEIGHT = _get("BM25_WEIGHT", 1.0, float)
MIN_SIMILARITY = _get("MIN_SIMILARITY", 0.35, float)  # relevance gate (cosine)
LATENCY_BUDGET_MS = _get("LATENCY_BUDGET_MS", 200, int)

# ---- Memory & personalisation ------------------------------------------
HISTORY_WINDOW = _get("HISTORY_WINDOW", 10, int)        # recent messages sent to the LLM
MEMORY_TOP_K = _get("MEMORY_TOP_K", 3, int)             # past exchanges recalled
MEMORY_MIN_SIMILARITY = _get("MEMORY_MIN_SIMILARITY", 0.55, float)
FACTS_ALWAYS_INCLUDE_UP_TO = _get("FACTS_ALWAYS_INCLUDE_UP_TO", 8, int)
FACTS_TOP_K = _get("FACTS_TOP_K", 6, int)
FACT_DEDUP_SIMILARITY = _get("FACT_DEDUP_SIMILARITY", 0.92, float)

# ---- Uploads ------------------------------------------------------------
MAX_UPLOAD_MB = _get("MAX_UPLOAD_MB", 10, int)
ALLOWED_EXTENSIONS = (".pdf", ".txt", ".md", ".docx")
