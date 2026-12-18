# Conversational AI Assistant

Memory-enabled, multi-user AI chatbot with **RAG over your own documents**, built with
**Python · Streamlit · Groq · LangChain · ChromaDB · FastEmbed · MySQL**.

## What it does

| Capability | How it is implemented |
|---|---|
| Persistent conversations | Users, chat sessions and messages in MySQL (SQLAlchemy); bcrypt auth |
| Semantic memory | Every exchange embedded into ChromaDB; recalled across **all** of a user's chats, filtered by `user_id` |
| Personalised responses | Durable user facts ("I'm preparing for GATE") extracted by the LLM, stored in MySQL + ChromaDB, injected into the prompt; viewable/deletable in the sidebar |
| RAG | Upload PDF / DOCX / TXT / MD → **500-token chunks, 50-token overlap** → **384-dim** `BAAI/bge-small-en-v1.5` embeddings (FastEmbed) → ChromaDB |
| Hybrid search | Dense cosine search + BM25, fused with **Reciprocal Rank Fusion** (k=60), relevance gate, per-user isolation |
| Latency | BM25 index cached in memory, query-embedding LRU cache, per-stage timings shown in the UI (budget: 200 ms) |
| Fast UX | Streaming answers; memory writes and fact extraction run in a background thread |
| Evaluation | `evaluation/run_eval.py`: 70 labelled queries, Hit@k / Precision@k / MRR / p50 / p95 latency for BM25 vs dense vs hybrid |

## Run it

```powershell
cd ChatBot
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# make sure MySQL is running and .env is filled (see .env.example)
python init_database.py            # creates the new tables (documents, user_facts); existing ones untouched
python -m scripts.reindex_memory   # optional, once: import your OLD chats into the new semantic memory

python -m streamlit run chatbot.py
```

macOS / Linux: activate with `source venv/bin/activate`. First launch downloads the ~130 MB embedding model.

## Using the new features

* **📎 in the chat box**: attach PDF / DOCX / TXT / MD files right next to the send button. They are indexed instantly
  and used for that same message (attach a file only, or a file plus a question).
* **Sidebar → 📄 Knowledge base**: also lets you upload, list and delete documents. Answers cite sources as `[1]`, `[2]`;
  an expander under the answer shows the chunks, cosine / BM25 scores and retrieval latency.
* **Sidebar → 🧠 Memory & personalization**: toggle document search / long-term memory, see and delete what
  the assistant remembers, or "Forget everything about me".
* Deleting a chat also deletes its vector memory.

## Measure the retrieval targets (precision ≥ 90 %, latency < 200 ms)

```powershell
python -m evaluation.run_eval                 # real bge-small-en-v1.5 pipeline
python -m evaluation.run_eval --k 3           # Hit@k used for the target (default 3)
python -m evaluation.run_eval --docs-dir my_docs --queries my_queries.json   # your own corpus
```

**Metric definitions.** A retrieved chunk is *relevant* if it comes from the labelled document and contains the
labelled evidence phrase. `Hit@k` = % of queries with ≥ 1 relevant chunk in the top k (this is the
"retrieval precision" target); `Precision@k` = average share of the top-k chunks that are relevant;
`MRR` = mean reciprocal rank. Latency covers query embedding + dense + BM25 + fusion on un-cached queries
after a warm-up, reported as p50/p95. The script exits non-zero if a target is missed and lists every missed query.

> The bundled corpus (11 short documents, 15 chunks, 70 queries) is a starter benchmark. For a number you can
> defend, run it on realistic documents of your own with 50+ labelled queries (`--docs-dir`, `--queries`).
> Only quote figures you have measured on your machine.

If precision is short, tune in `.env`: `MIN_SIMILARITY`, `RAG_TOP_K`, `DENSE_WEIGHT` / `BM25_WEIGHT`,
`EMBED_QUERY_PREFIX="Represent this sentence for searching relevant passages: "`.

## Tests

```powershell
python -m pytest tests -q
```

29 tests cover chunking, BM25, hybrid fusion, user isolation, document ingestion (txt/md/docx/pdf),
memory, personalisation, chat-history ordering and a full Streamlit end-to-end flow (fake LLM, offline embedder).

## Project structure

```
chatbot.py              Streamlit UI (auth, chat, sidebar, sources)
auth.py                 signup / login (bcrypt)
database.py  models.py  MySQL engine + tables (users, chat_sessions, messages, documents, user_facts)
config.py               every tunable setting (override in .env)
services/
  chunking.py           500/50 token chunker, sentence-aware
  embeddings.py         FastEmbed bge-small (384-d) + query cache
  vector_store.py       ChromaDB collections: kb_chunks, chat_memory, user_facts (cosine)
  bm25.py               inverted-index BM25
  retriever.py          hybrid search + RRF + timings
  documents.py          PDF/DOCX/TXT/MD ingestion
  memory.py             semantic recall, user facts, background worker
  chat_store.py         MySQL chat CRUD
  llm.py                LangChain prompt | ChatGroq | parser
  container.py          wires services together
evaluation/             run_eval.py, test_queries.json, sample_docs/
scripts/reindex_memory.py
tests/
examples/               your earlier learning scripts
```

## Notes

* Old `chroma_db/` data is untouched; the new system uses new collections (`kb_chunks`, `chat_memory`, `user_facts`).
* "Tokens" are counted as words + punctuation (no model download needed), which tracks BGE word-pieces
  closely for normal prose; BGE truncates inputs at 512 tokens, so 500 leaves a safety margin.
* Never commit `.env`. Rotate your Groq key if it has been shared.

**Author:** Shivam Upadhyay
