"""Long-term memory: (1) semantic recall of past conversations, (2) durable user facts."""
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor

import config
from database import SessionLocal
from models import UserFact, new_id, utcnow
from services.vector_store import VectorStore

log = logging.getLogger(__name__)

MAX_STORED_CHARS = 4000     # cap on text kept per remembered exchange
MAX_EMBED_CHARS = 1500      # what we actually embed (bge reads at most 512 tokens)


class ConversationMemory:
    """Embeds every exchange so relevant moments from *any* past chat can be recalled."""

    def __init__(self, store: VectorStore, embedder):
        self.store, self.embedder = store, embedder

    def save_exchange(self, user_id, session_id, user_message, assistant_message):
        text = f"User: {user_message}\nAssistant: {assistant_message}"
        embed_text = f"{user_message}\n{assistant_message}"[:MAX_EMBED_CHARS]
        self.store.memory.add(
            ids=[new_id()],
            documents=[text[:MAX_STORED_CHARS]],
            embeddings=[self.embedder.embed_query(embed_text)],
            metadatas=[{"user_id": user_id, "session_id": session_id, "timestamp": utcnow().isoformat()}],
        )

    def recall(self, user_id, session_id, query, recent_texts=(), k=None):
        """Top-k semantically similar past exchanges across all of the user's chats."""
        k = k or config.MEMORY_TOP_K
        qvec = self.embedder.embed_query(query)
        rows = VectorStore.query(self.store.memory, qvec, {"user_id": user_id}, k + 6)
        recent = " ".join(recent_texts)
        results = []
        for row in rows:
            if row["similarity"] < config.MEMORY_MIN_SIMILARITY:
                continue
            first_line = row["text"].split("\n", 1)[0][len("User: "):]
            if first_line and first_line in recent:   # already in the short-term window
                continue
            row["same_session"] = row["metadata"].get("session_id") == session_id
            results.append(row)
        return results[:k]

    def delete_session(self, user_id, session_id):
        self.store.memory.delete(where={"$and": [{"user_id": user_id}, {"session_id": session_id}]})

    def rebuild_from_messages(self, user_id, session_id, messages):
        """Used by scripts/reindex_memory.py to restore vectors from MySQL history."""
        pairs = zip(messages[::2], messages[1::2])
        for user_msg, assistant_msg in pairs:
            if user_msg["role"] == "user" and assistant_msg["role"] == "assistant":
                self.save_exchange(user_id, session_id, user_msg["content"], assistant_msg["content"])


# --------------------------------------------------------------------------------------
# Personalisation: durable facts about the user
# --------------------------------------------------------------------------------------

_DISCLOSURE_CUES = re.compile(
    r"\b(i am|i'm|im|my|i like|i love|i prefer|i hate|i dislike|i work|i study|i live|"
    r"i use|i want to|i need to|i'm learning|i am learning|call me|remember|for me|"
    r"i speak|i have|i've been)\b",
    re.IGNORECASE,
)

_FACT_PROMPT = """Extract durable personal facts about the USER from the message below.
Only include things the user says about themselves that stay true over time
(name, job, studies, location, skills, goals, preferences, tools they use, how they like answers).
Do NOT include questions, one-off requests, or anything about the assistant.
Write each fact as a short third-person sentence, e.g. "The user is studying for GATE."
Reply with ONLY a JSON array of strings. Reply [] if there is nothing durable.

USER MESSAGE:
{message}"""


def looks_personal(message: str) -> bool:
    return bool(_DISCLOSURE_CUES.search(message))


def parse_fact_list(raw: str):
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if not match:
        return []
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return []
    facts = [f.strip() for f in data if isinstance(f, str) and 3 < len(f.strip()) <= 300]
    return facts[:5]


class UserFacts:
    def __init__(self, store: VectorStore, embedder, llm=None):
        self.store, self.embedder, self.llm = store, embedder, llm

    # -- extraction (cheap heuristic gate -> one small LLM call) ---------------------
    def extract(self, user_message):
        if self.llm is None or not looks_personal(user_message):
            return []
        try:
            reply = self.llm.invoke(_FACT_PROMPT.format(message=user_message[:1500]))
            return parse_fact_list(getattr(reply, "content", str(reply)))
        except Exception as error:  # personalisation must never break chat
            log.warning("fact extraction failed: %s", error)
            return []

    def learn_from(self, user_id, session_id, user_message):
        facts = self.extract(user_message)
        return self.add_facts(user_id, facts, session_id) if facts else []

    # -- storage -----------------------------------------------------------------------
    def add_facts(self, user_id, facts, session_id=None):
        added = []
        for fact in facts:
            vec = self.embedder.embed_query(fact)
            nearest = VectorStore.query(self.store.facts, vec, {"user_id": user_id}, 1)
            if nearest and nearest[0]["similarity"] >= config.FACT_DEDUP_SIMILARITY:
                continue  # already known
            fact_id = new_id()
            db = SessionLocal()
            try:
                db.add(UserFact(id=fact_id, user_id=user_id, fact=fact, source_session_id=session_id))
                db.commit()
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()
            self.store.facts.add(
                ids=[fact_id], documents=[fact], embeddings=[vec], metadatas=[{"user_id": user_id}]
            )
            added.append(fact)
        return added

    def list_facts(self, user_id):
        db = SessionLocal()
        try:
            rows = db.query(UserFact).filter_by(user_id=user_id).order_by(UserFact.created_at.asc()).all()
            return [{"id": f.id, "fact": f.fact} for f in rows]
        finally:
            db.close()

    def delete_fact(self, user_id, fact_id):
        db = SessionLocal()
        try:
            row = db.query(UserFact).filter_by(id=fact_id, user_id=user_id).first()
            if not row:
                return False
            db.delete(row)
            db.commit()
        finally:
            db.close()
        self.store.facts.delete(ids=[fact_id])
        return True

    def clear(self, user_id):
        for fact in self.list_facts(user_id):
            self.delete_fact(user_id, fact["id"])

    def relevant_facts(self, user_id, query):
        """Few facts -> include all (always-on personalisation). Many -> semantic top-k."""
        facts = self.list_facts(user_id)
        if len(facts) <= config.FACTS_ALWAYS_INCLUDE_UP_TO:
            return [f["fact"] for f in facts]
        rows = VectorStore.query(
            self.store.facts, self.embedder.embed_query(query), {"user_id": user_id}, config.FACTS_TOP_K
        )
        return [r["text"] for r in rows]


class BackgroundWorker:
    """Runs memory writes after the answer is shown so they never add chat latency."""

    def __init__(self, workers=2):
        self.pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="memory")

    def submit(self, fn, *args, **kwargs):
        def runner():
            try:
                return fn(*args, **kwargs)
            except Exception:
                log.exception("background task failed")
        return self.pool.submit(runner)

    def flush(self):
        """Block until queued work finishes (tests / scripts)."""
        self.pool.submit(lambda: None).result()
        self.pool.shutdown(wait=True)
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="memory")
