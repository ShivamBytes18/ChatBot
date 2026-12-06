
import bcrypt

from database import SessionLocal
from models import User


def hash_password(password):
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password, password_hash):
    return bcrypt.checkpw(
        password.encode("utf-8"),
        password_hash.encode("utf-8")
    )


def signup(name, email, password):
    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return False, "All fields are required."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if len(password.encode("utf-8")) > 72:
        return False, "Password is too long."

    db = SessionLocal()

    try:
        existing_user = db.query(User).filter_by(email=email).first()

        if existing_user:
            return False, "An account with this email already exists."

        user = User(
            name=name,
            email=email,
            password_hash=hash_password(password)
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return True, {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def login(email, password):
    email = email.strip().lower()

    db = SessionLocal()

    try:
        user = db.query(User).filter_by(email=email).first()

        if not user or not verify_password(
            password,
            user.password_hash
        ):
            return False, "Invalid email or password."

        return True, {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }

    finally:
        db.close()


def logout():
    import streamlit as st

    for key in list(st.session_state.keys()):
        del st.session_state[key]
