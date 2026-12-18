"""MySQL persistence for chat sessions and messages."""
from sqlalchemy import case

from database import SessionLocal
from models import ChatSession, Message, utcnow


def _owned_chat(db, user_id, session_id):
    return db.query(ChatSession).filter_by(id=session_id, user_id=user_id).first()


# MySQL DATETIME has 1-second precision, so a user message and its reply often share a
# timestamp. Ordering by role as a tie-breaker keeps "user" before "assistant".
_ORDER = (Message.created_at, case((Message.role == "user", 0), else_=1))


def create_chat_session(user_id):
    db = SessionLocal()
    try:
        chat = ChatSession(user_id=user_id, title="New Chat")
        db.add(chat)
        db.commit()
        db.refresh(chat)
        return chat.id
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_user_sessions(user_id):
    db = SessionLocal()
    try:
        rows = (
            db.query(ChatSession).filter_by(user_id=user_id)
            .order_by(ChatSession.updated_at.desc()).all()
        )
        return [{"id": c.id, "title": c.title} for c in rows]
    finally:
        db.close()


def get_chat_history(user_id, session_id, limit=None):
    """Full history, or only the most recent ``limit`` messages (oldest first)."""
    db = SessionLocal()
    try:
        if not _owned_chat(db, user_id, session_id):
            return []
        query = db.query(Message).filter_by(session_id=session_id)
        if limit:
            rows = list(reversed(
                query.order_by(Message.created_at.desc(), case((Message.role == "user", 1), else_=0))
                .limit(limit).all()
            ))
        else:
            rows = query.order_by(*_ORDER).all()
        return [{"role": m.role, "content": m.content} for m in rows]
    finally:
        db.close()


def save_exchange(user_id, session_id, user_message, assistant_message):
    db = SessionLocal()
    try:
        chat = _owned_chat(db, user_id, session_id)
        if not chat:
            raise ValueError("Chat session not found.")
        db.add_all([
            Message(session_id=session_id, role="user", content=user_message),
            Message(session_id=session_id, role="assistant", content=assistant_message),
        ])
        if chat.title == "New Chat":
            chat.title = user_message[:35] + ("..." if len(user_message) > 35 else "")
        chat.updated_at = utcnow()
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def rename_chat(user_id, session_id, new_title):
    db = SessionLocal()
    try:
        chat = _owned_chat(db, user_id, session_id)
        if not chat:
            return False
        chat.title = new_title
        chat.updated_at = utcnow()
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def delete_chat(user_id, session_id):
    db = SessionLocal()
    try:
        chat = _owned_chat(db, user_id, session_id)
        if not chat:
            return False
        db.delete(chat)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
