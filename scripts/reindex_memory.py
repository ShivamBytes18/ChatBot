"""Rebuild semantic chat memory (ChromaDB) from the history already stored in MySQL.

Run once after upgrading so your old conversations are searchable by the new memory system:

    python -m scripts.reindex_memory            # add memory for sessions that have none yet
    python -m scripts.reindex_memory --wipe     # delete all chat memory first, then rebuild
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
from database import SessionLocal, init_db  # noqa: E402
from models import ChatSession  # noqa: E402
from services import chat_store  # noqa: E402
from services.embeddings import build_embedder  # noqa: E402
from services.memory import ConversationMemory  # noqa: E402
from services.vector_store import VectorStore  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wipe", action="store_true", help="clear the chat_memory collection first")
    args = ap.parse_args()

    init_db()
    store = VectorStore(config.CHROMA_DIR)
    memory = ConversationMemory(store, build_embedder())

    if args.wipe:
        ids = store.memory.get()["ids"]
        if ids:
            store.memory.delete(ids=ids)
        print(f"Wiped {len(ids)} existing memories.")

    db = SessionLocal()
    try:
        sessions = [(s.user_id, s.id) for s in db.query(ChatSession).all()]
    finally:
        db.close()

    added = skipped = 0
    for user_id, session_id in sessions:
        if store.memory.get(where={"$and": [{"user_id": user_id}, {"session_id": session_id}]}, limit=1)["ids"]:
            skipped += 1
            continue
        messages = chat_store.get_chat_history(user_id, session_id)
        memory.rebuild_from_messages(user_id, session_id, messages)
        added += len(messages) // 2
    print(f"Indexed {added} exchanges from {len(sessions) - skipped} sessions ({skipped} sessions already indexed).")


if __name__ == "__main__":
    main()
