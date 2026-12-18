# Conversational AI Assistant

A memory-enabled, multi-user AI chatbot with **RAG over your own documents**, built with
**Python · Streamlit · Groq · LangChain · ChromaDB · FastEmbed · MySQL**.

Attach a PDF in the chat box and ask questions about it, the way you would in ChatGPT. The assistant also
remembers past conversations and facts about you, and can recall them in later chats.

---

## Table of contents

1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [Architecture](#architecture)
4. [Data model](#data-model)
5. [How the key parts work](#how-the-key-parts-work)
6. [Project structure](#project-structure)
7. [Setup and run](#setup-and-run)
8. [Using the app](#using-the-app)
9. [Configuration reference](#configuration-reference)
10. [Evaluation](#evaluation-retrieval-precision-and-latency)
11. [Tests](#tests)
12. [Security and privacy](#security-and-privacy)
13. [Troubleshooting](#troubleshooting)
14. [Limitations](#limitations)

---

## Features

| Capability | How it is implemented |
|---|---|
| Accounts | Sign up / login with bcrypt-hashed passwords; every record is scoped to a user |
| Persistent conversations | Users, chat sessions and messages stored in MySQL (SQLAlchemy); rename and delete chats |
| ChatGPT-style file chat | Attach PDF / DOCX / TXT / MD with 📎 in the chat box. Overview questions ("summarize this PDF") read the whole file; specific questions use hybrid search inside it |
| RAG | **500-token chunks, 50-token overlap** → **384-dim** `BAAI/bge-small-en-v1.5` embeddings (FastEmbed) → ChromaDB |
| Hybrid search | Dense cosine search + BM25, fused with **Reciprocal Rank Fusion** (k = 60), relevance gate, per-user isolation |
| Cited answers | Answers cite sources as `[1]`, `[2]`; an expander shows chunks, cosine / BM25 scores and retrieval latency |
| Semantic memory | Every exchange is embedded; relevant moments from **any** past chat are recalled |
| Personalisation | Durable facts about you ("I'm preparing for GATE") are extracted, stored, and injected into the prompt. You can view and delete them |
| Low latency | In-memory BM25 index, query-embedding LRU cache, per-stage timings (budget 200 ms) |
| Fast UX | Streaming answers; memory writes and fact extraction run in a background thread |
| Evaluation | `evaluation/run_eval.py`: 70 labelled queries, Hit@k / Precision@k / MRR / p50 / p95 for BM25 vs dense vs hybrid |

---

## Tech stack

| Layer | Technology |
|---|---|
| UI | Streamlit (chat UI, streaming, file attachments in `st.chat_input`) |
| LLM | Groq via `langchain-groq` (`ChatGroq`), default model `openai/gpt-oss-20b` |
| Orchestration | LangChain Core (`ChatPromptTemplate`, `MessagesPlaceholder`, LCEL `prompt \| llm \| parser`) |
| Embeddings | FastEmbed (ONNX) with `BAAI/bge-small-en-v1.5`, 384 dimensions |
| Vector database | ChromaDB (persistent, cosine space) |
| Lexical search | Custom BM25 (inverted index, light stemmer, stop words) |
| Relational database | MySQL via SQLAlchemy + PyMySQL |
| Auth | bcrypt |
| Document parsing | `pypdf`, `python-docx` |

---

## Architecture

### 1. System overview

```mermaid
flowchart LR
    U["User (browser)"] --> UI["Streamlit UI<br/>chatbot.py"]

    subgraph Services["services/ (built once, cached)"]
        RET["HybridRetriever<br/>dense + BM25 + RRF"]
        DOC["DocumentService<br/>extract, chunk, embed, store"]
        MEM["ConversationMemory<br/>semantic recall"]
        FAC["UserFacts<br/>personalisation"]
        CS["chat_store<br/>chat CRUD"]
        EMB["Embedder<br/>FastEmbed bge-small, 384-d"]
        CHAIN["LangChain chain<br/>prompt, ChatGroq, parser"]
        BG["BackgroundWorker<br/>thread pool"]
    end

    UI --> RET
    UI --> DOC
    UI --> MEM
    UI --> FAC
    UI --> CS
    UI --> CHAIN
    UI --> BG

    DOC --> EMB
    RET --> EMB
    MEM --> EMB
    FAC --> EMB

    subgraph Chroma["ChromaDB (./chroma_db)"]
        KB[("kb_chunks<br/>document chunks")]
        CM[("chat_memory<br/>past exchanges")]
        UF[("user_facts<br/>facts about the user")]
    end

    subgraph MySQL["MySQL"]
        T1[("users")]
        T2[("chat_sessions")]
        T3[("messages")]
        T4[("documents")]
        T5[("user_facts")]
    end

    RET --> KB
    DOC --> KB
    DOC --> T4
    MEM --> CM
    FAC --> UF
    FAC --> T5
    CS --> T2
    CS --> T3
    UI --> T1

    CHAIN --> GROQ["Groq API"]
    FAC --> GROQ
```

MySQL is the **source of truth** for accounts, chats, document records and user facts.
ChromaDB holds the **vectors** used for semantic search. Every vector carries a `user_id`,
and every query filters on it, so one user can never retrieve another user's data.

### 2. Ingestion flow (attaching a file)

```mermaid
flowchart LR
    A["File attached with the paperclip<br/>PDF / DOCX / TXT / MD"] --> B["extract_text()<br/>pypdf / python-docx / utf-8"]
    B --> C["chunk_text()<br/>500 tokens, 50 overlap,<br/>sentence-aware"]
    C --> D["Embedder.embed_documents()<br/>384-d vectors, batched"]
    D --> E[("ChromaDB kb_chunks<br/>text + vector + metadata")]
    C --> F[("MySQL documents<br/>filename, chunks, tokens")]
    E --> G["BM25 cache invalidated<br/>rebuilt on next search"]
    F --> H["Document id added to the<br/>active documents of this chat"]
```

A file with the same name replaces the old version. Scanned PDFs with no text layer are rejected
with a clear message (they need OCR first).

### 3. Query flow (asking a question)

```mermaid
sequenceDiagram
    actor U as User
    participant UI as Streamlit UI
    participant R as HybridRetriever
    participant M as Memory and Facts
    participant DB as MySQL
    participant L as Groq LLM
    participant BG as Background worker

    U->>UI: question (optionally with attached files)
    UI->>UI: index any attached files first
    UI->>R: retrieve context (attached docs first)
    R-->>UI: top chunks + scores + latency
    UI->>M: profile facts + related past chats
    M-->>UI: facts, recalled exchanges
    UI->>DB: last 10 messages
    DB-->>UI: recent history
    UI->>L: system prompt (profile, documents, memories) + history + question
    L-->>UI: streamed answer
    UI-->>U: answer, sources, latency
    UI->>DB: save exchange (synchronous)
    UI->>BG: save vector memory, extract user facts
    BG->>M: write to ChromaDB / MySQL (after the answer is shown)
```

### 4. Hybrid retrieval

```mermaid
flowchart TB
    Q["Query"] --> E["Embed query<br/>(LRU cached)"]
    Q --> K["BM25 over cached inverted index"]
    E --> D["Dense search in ChromaDB<br/>cosine, top 20, filtered by user_id"]
    D --> F["Reciprocal Rank Fusion<br/>score = sum of weight / (60 + rank)"]
    K --> F
    F --> G["Relevance gate<br/>cosine >= 0.35 OR BM25 rank <= 3"]
    G --> H["Top 4 chunks into the prompt"]
```

### 5. Which context is used for a question

```mermaid
flowchart TD
    S["New question"] --> A{"Files attached<br/>in this chat?"}
    A -- no --> ALL["Hybrid search over the whole knowledge base"]
    A -- yes --> O{"Overview question?<br/>summarize, about this PDF, key points..."}
    O -- yes --> OV["Evenly spaced chunks across the whole file<br/>(up to 8, always first and last)"]
    O -- no --> SC["Hybrid search inside the attached files only"]
    SC --> R{"Any relevant chunk?"}
    R -- no --> ALL
    R -- yes --> USE["Use these chunks"]
    OV --> USE
    ALL --> USE
```

---

## Data model

### MySQL (source of truth)

| Table | Purpose | Key columns |
|---|---|---|
| `users` | Accounts | `id` (UUID), `name`, `email` (unique), `password_hash` |
| `chat_sessions` | Conversations | `id`, `user_id`, `title`, `created_at`, `updated_at` |
| `messages` | Chat history | `id`, `session_id`, `role`, `content`, `created_at` (index on `session_id, created_at`) |
| `documents` | Uploaded files | `id`, `user_id`, `filename`, `file_type`, `size_bytes`, `num_chunks`, `num_tokens` |
| `user_facts` | Durable facts about the user | `id`, `user_id`, `fact`, `source_session_id` |

`init_db()` creates any missing tables automatically. It never alters existing ones.

### ChromaDB (vectors, all collections use cosine distance)

| Collection | Stores | Metadata |
|---|---|---|
| `kb_chunks` | Document chunks (id `docId:chunkIndex`) | `user_id`, `doc_id`, `filename`, `chunk_index`, `tokens` |
| `chat_memory` | One record per past exchange | `user_id`, `session_id`, `timestamp` |
| `user_facts` | One record per fact (same id as the MySQL row) | `user_id` |

---

## How the key parts work

### Chunking (`services/chunking.py`)
Text is split into windows of at most **500 tokens** with **50 tokens of overlap**, so a sentence at a
boundary appears in both neighbouring chunks. Each chunk prefers to end at a sentence or paragraph
boundary. A token is a word or a punctuation mark, which tracks BGE word-pieces closely for normal prose.
BGE truncates inputs at 512 tokens, so 500 leaves a safety margin.

### Embeddings (`services/embeddings.py`)
FastEmbed runs `BAAI/bge-small-en-v1.5` through ONNX Runtime on the CPU and returns **384-dimensional**
vectors. The embedder checks the dimension at start-up and raises a clear error if the model is wrong.
Repeated queries are served from an LRU cache and skip the model entirely.

### Hybrid search (`services/retriever.py`, `services/bm25.py`)
* **Dense**: ChromaDB cosine search, top 20 candidates, filtered by `user_id`.
* **Lexical**: BM25 (k1 = 1.5, b = 0.75) over an in-memory inverted index, with stop-word removal and a light
  stemmer so "embedding" and "embeddings" match. The index is cached per user and rebuilt only when
  documents change.
* **Fusion**: Reciprocal Rank Fusion, `sum(weight / (60 + rank))`. This uses ranks only, so BM25 scores and
  cosine similarities need no shared scale.
* **Relevance gate**: a chunk is kept if its cosine similarity is at least `MIN_SIMILARITY` (0.35) or it is a top-3
  BM25 hit. Small talk therefore does not pull unrelated documents into the prompt.
* **Timings**: embed, dense, BM25 and fusion times are measured and shown under every answer.

### Conversation memory (`services/memory.py`)
After each answer, the exchange is embedded and stored in `chat_memory` by a background thread, so you
never wait for it. On a new question, similar exchanges from **all of your chats** are recalled (similarity at
least 0.55). Exchanges already in the last 10 messages are skipped to avoid duplicates. Deleting a chat deletes its
vector memories too.

### Personalisation (`services/memory.py`)
A cheap regex checks whether your message sounds personal ("I am", "my", "I prefer", ...). Only then is one small
LLM call made to extract durable facts as short sentences. Facts are de-duplicated by embedding similarity (0.92),
stored in MySQL and ChromaDB, and injected into the system prompt. With 8 or fewer facts, all are included; with more,
the most relevant ones are retrieved. You can delete any fact, or all of them, from the sidebar.

### Prompt assembly (`services/llm.py`)
The system prompt has three labelled sections: **USER PROFILE**, **DOCUMENT CONTEXT** (numbered sources) and
**PAST CONVERSATIONS**. The last 10 messages are sent as real chat turns, followed by the new question.
The chain is `prompt | ChatGroq | StrOutputParser`, and answers are streamed to the UI.

### Latency design
* BM25 index cached in memory (rebuilt only when documents change)
* Query-embedding LRU cache
* ChromaDB queries filtered and limited to 20 candidates per retriever
* Memory writes and fact extraction run in a background thread pool
* Services (embedding model, vector store) are built once per server with `st.cache_resource`

---

## Project structure

```
ChatBot/
├── chatbot.py              Streamlit UI: auth, chat, file attachments, sidebar, sources
├── auth.py                 signup / login (bcrypt)
├── database.py             SQLAlchemy engine and session (MySQL; DATABASE_URL override for tests)
├── models.py               users, chat_sessions, messages, documents, user_facts
├── init_database.py        creates tables
├── config.py               every tunable setting (override in .env)
├── requirements.txt
├── .env.example
│
├── services/
│   ├── chunking.py         500/50 token, sentence-aware chunker
│   ├── embeddings.py       FastEmbed bge-small (384-d) + query cache
│   ├── vector_store.py     ChromaDB collections (cosine)
│   ├── bm25.py             inverted-index BM25
│   ├── retriever.py        hybrid search, RRF, doc scoping, overview retrieval
│   ├── documents.py        PDF / DOCX / TXT / MD ingestion
│   ├── memory.py           semantic recall, user facts, background worker
│   ├── chat_store.py       MySQL chat CRUD
│   ├── llm.py              LangChain prompt, ChatGroq, parser
│   └── container.py        wires all services together
│
├── evaluation/
│   ├── run_eval.py         precision and latency benchmark
│   ├── test_queries.json   70 labelled queries
│   └── sample_docs/        11 sample documents
│
├── scripts/reindex_memory.py   rebuild vector memory from MySQL history
├── tests/                      30 automated tests
└── examples/                   earlier learning scripts
```

---

## Setup and run

**Requirements:** Python 3.10+, a running MySQL server, and a Groq API key.

1. **Create the database** (once):
   ```sql
   CREATE DATABASE ai_chatbot CHARACTER SET utf8mb4;
   ```

2. **Create `.env`** from `.env.example`:
   ```env
   GROQ_API_KEY=your_groq_api_key

   DB_HOST=localhost
   DB_PORT=3306
   DB_NAME=ai_chatbot
   DB_USER=chatbot_user
   DB_PASSWORD=your_mysql_password
   ```

3. **Install and run** from inside the folder that contains `chatbot.py` and `requirements.txt`:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt

   python init_database.py            # creates the tables (existing ones untouched)
   python -m scripts.reindex_memory   # optional, once: import OLD chats into semantic memory

   python -m streamlit run chatbot.py
   ```
   macOS / Linux: activate with `source venv/bin/activate`.

The first launch downloads the ~130 MB embedding model. Open http://localhost:8501.

---

## Using the app

* **Chat with a file**: click 📎 in the chat box, attach a PDF / DOCX / TXT / MD file (optionally type a
  question) and send. Files attached in a chat stay active for that chat.
  * *"Summarize this PDF"*, *"what is this about?"* → reads the whole file, start to end.
  * *"What does section 3 say about X?"* → hybrid search inside the attached file.
  * Anything else → searches your full knowledge base.
* **Sources**: open the "sources" expander under an answer to see chunks, cosine / BM25 scores and retrieval time.
* **Sidebar → 📄 Knowledge base**: upload, list and delete documents.
* **Sidebar → 🧠 Memory & personalization**: switch document search and long-term memory on or off, see what the
  assistant remembers about you, delete single facts, or press "Forget everything about me".
* **Manage chats**: create, rename and delete conversations from the sidebar.

---

## Configuration reference

All settings live in `config.py` and can be overridden in `.env`.

| Variable | Default | Meaning |
|---|---|---|
| `GROQ_API_KEY` | none (required) | Groq API key |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Chat model |
| `LLM_TEMPERATURE` | `0.5` | Sampling temperature |
| `DB_HOST` `DB_PORT` `DB_NAME` `DB_USER` `DB_PASSWORD` | localhost / 3306 / none | MySQL connection |
| `DATABASE_URL` | none | Full SQLAlchemy URL override (for example `sqlite:///test.db`) |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Must output 384 dimensions |
| `EMBEDDING_BACKEND` | `fastembed` | `hash` is an offline stand-in for tests only |
| `EMBED_QUERY_PREFIX` | empty | Optional BGE query instruction |
| `QUERY_CACHE_SIZE` | `512` | Cached query embeddings |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `500` / `50` | Tokens per chunk / shared tokens |
| `CHROMA_DIR` | `./chroma_db` | Vector store folder |
| `RAG_TOP_K` | `4` | Chunks placed in the prompt |
| `DENSE_CANDIDATES` / `BM25_CANDIDATES` | `20` / `20` | Candidates per retriever before fusion |
| `RRF_K` | `60` | RRF constant |
| `DENSE_WEIGHT` / `BM25_WEIGHT` | `1.0` / `1.0` | Weight of each retriever in fusion |
| `MIN_SIMILARITY` | `0.35` | Cosine relevance gate for documents |
| `LATENCY_BUDGET_MS` | `200` | Budget shown with the retrieval timing |
| `HISTORY_WINDOW` | `10` | Recent messages sent to the model |
| `MEMORY_TOP_K` | `3` | Past exchanges recalled |
| `MEMORY_MIN_SIMILARITY` | `0.55` | Similarity needed to recall an exchange |
| `FACTS_ALWAYS_INCLUDE_UP_TO` | `8` | Include all facts up to this many |
| `FACTS_TOP_K` | `6` | Facts retrieved when there are more |
| `FACT_DEDUP_SIMILARITY` | `0.92` | Similarity above which a fact counts as a duplicate |
| `MAX_UPLOAD_MB` | `10` | Largest accepted file |

---

## Evaluation (retrieval precision and latency)

```powershell
python -m evaluation.run_eval                 # real bge-small-en-v1.5 pipeline
python -m evaluation.run_eval --k 3           # Hit@k used for the target (default 3)
python -m evaluation.run_eval --docs-dir my_docs --queries my_queries.json   # your own corpus
```

The script indexes the sample documents with the same code the app uses, runs every query in three modes
(BM25 only, dense only, hybrid), and prints a table. It exits with a non-zero code if a target is missed and
lists every missed query. Results are saved to `evaluation/results/latest.json`.

**Metric definitions**

| Metric | Meaning |
|---|---|
| Relevant chunk | Comes from the labelled document and contains the labelled evidence phrase |
| Hit@k | % of queries with at least one relevant chunk in the top k (the "retrieval precision" target) |
| Precision@k | Average share of the top-k chunks that are relevant |
| MRR | Mean reciprocal rank of the first relevant chunk |
| Latency | Query embedding + dense + BM25 + fusion, on un-cached queries after a warm-up (p50 / p95) |

**Targets:** Hit@3 ≥ 90 % across 70 queries, and p95 retrieval latency ≤ 200 ms.

> The bundled corpus (11 short documents, 15 chunks, 70 queries) is a starter benchmark. For a number you can
> defend, run it on realistic documents of your own with 50+ labelled queries (`--docs-dir`, `--queries`).
> Only quote figures you have measured on your machine.

**If precision is short**, tune in `.env`: `MIN_SIMILARITY`, `RAG_TOP_K`, `DENSE_WEIGHT` / `BM25_WEIGHT`, and
`EMBED_QUERY_PREFIX="Represent this sentence for searching relevant passages: "`.

---

## Tests

```powershell
python -m pytest tests -q
```

30 tests run offline (fake LLM, hash embedder, temporary SQLite) and cover:

* chunking: size limit, exact overlap, sentence boundaries, termination
* BM25, stemming and hybrid fusion
* per-user isolation of documents, memories and facts
* document ingestion for txt / md / docx / pdf, replacement and deletion
* conversation memory, fact extraction, de-duplication and cleanup
* chat-history ordering and ownership
* end-to-end Streamlit flows: sign-up, streaming chat, personalisation, file attachments,
  "summarize this PDF" and scoped questions

---

## Security and privacy

* Passwords are hashed with bcrypt (salted); plain text is never stored.
* Every query on documents, memories and facts filters on `user_id`.
* Chats and documents can only be read or deleted by their owner.
* Users can view and delete everything the assistant remembers, and can switch memory off.
* Never commit `.env`. Rotate your Groq key if it has been shared.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Could not open requirements file` | You are in the wrong folder. `cd` into the folder that contains `chatbot.py` and `requirements.txt` |
| `GROQ_API_KEY not found` | Add it to `.env` in the project folder |
| MySQL connection error | Check that MySQL is running and the `DB_*` values and database name are correct |
| No 📎 button in the chat box | Upgrade Streamlit: `python -m pip install -U "streamlit>=1.43"` |
| Slow first start | The embedding model (~130 MB) is downloaded once and then cached |
| `PermissionError` when the evaluation finishes (Windows) | Use the latest `evaluation/run_eval.py` (it ignores temp-folder cleanup errors) |
| PDF says "No readable text" | The PDF is a scan; run OCR on it first |
| `Activate.ps1` blocked | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once |

---

## Limitations

* Which files count as "attached in this chat" is tracked per browser session. After a page reload, attached files
  stay searchable, but overview questions use your whole knowledge base until you attach again.
* Scanned or image-only PDFs are not supported (no OCR).
* Sources shown under an answer are not saved with the chat history.
* Retrieval precision and latency depend on your documents and hardware; measure them with `evaluation.run_eval`.

**Author:** Shivam Upadhyay