"""End-to-end test of the Streamlit app with a fake LLM and an offline embedder."""
import os

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from services import container
from tests.fakes import CALLS, FakeChat

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "chatbot.py")
holder = {}


@pytest.fixture
def app(tmp_path, monkeypatch):
    st.cache_resource.clear()
    real_build = container.build_services

    def fake_build():
        holder["svc"] = real_build(llm=FakeChat(), persist_dir=str(tmp_path / "chroma"))
        return holder["svc"]

    monkeypatch.setattr(container, "build_services", fake_build)
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    return at


def _signup(at, email):
    for w in at.text_input:
        if w.label == "Full Name":
            w.set_value("Shivam")
        elif w.label == "Email Address":
            w.set_value(email)
        elif w.label in ("Create Password", "Confirm Password"):
            w.set_value("supersecret1")
    next(b for b in at.button if b.label == "Create Account").click()
    at.run()


def test_login_page_then_signup_then_chat_with_memory(app):
    assert any(b.label == "Create Account" for b in app.button)      # auth page first
    _signup(app, "apptest@example.com")
    assert not app.exception, app.exception
    assert any(b.label == "＋ New Chat" for b in app.button)          # main UI reached

    # 1) first message: answer is streamed, saved, personal fact learned in background
    CALLS.clear()
    app.chat_input[0].set_value("I'm preparing for the GATE exam").run()
    assert not app.exception, app.exception
    assert any("Echo: I'm preparing for the GATE exam" in m.markdown[0].value for m in app.chat_message)

    holder["svc"].worker.flush()
    uid = app.session_state["user"]["id"]
    assert holder["svc"].facts.list_facts(uid)[0]["fact"] == "The user is preparing for the GATE exam."
    assert holder["svc"].store.memory.count() == 1

    # 2) next message: profile fact + history are injected into the prompt
    CALLS.clear()
    app.chat_input[0].set_value("Suggest a study plan").run()
    assert not app.exception, app.exception
    system_prompt = CALLS[0][0].content
    assert "The user is preparing for the GATE exam." in system_prompt
    assert any(m.content == "I'm preparing for the GATE exam" for m in CALLS[0])   # history as real turns

    # 3) uploaded knowledge is retrieved and cited
    holder["svc"].documents.ingest_file(uid, "notes.txt", b"Reciprocal rank fusion uses the constant k equal to 60.")
    CALLS.clear()
    app.chat_input[0].set_value("what constant does reciprocal rank fusion use").run()
    assert not app.exception, app.exception
    assert "source: notes.txt" in CALLS[0][0].content
    assert any("source(s)" in e.label for e in app.expander)


def test_login_with_wrong_password_is_rejected_then_correct_works(app):
    _signup(app, "login-test@example.com")
    assert not app.exception, app.exception
    from auth import login
    assert login("login-test@example.com", "wrong-password")[0] is False
    ok, user = login("login-test@example.com", "supersecret1")
    assert ok and user["email"] == "login-test@example.com"


def test_attach_file_in_chat_box(app):
    _signup(app, "attach@example.com")
    uid = app.session_state["user"]["id"]
    svc = holder["svc"]

    # file only -> indexed, confirmation saved, no LLM call
    CALLS.clear()
    app.chat_input[0].upload("facts.txt", b"The warp drive of the Zorblax ship runs on purple crystals.").run()
    assert not app.exception, app.exception
    assert [d["filename"] for d in svc.documents.list_documents(uid)] == ["facts.txt"]
    assert CALLS == []
    assert any("Added to your knowledge base" in s.value for s in app.success)

    # file + question in the same message -> new file is searchable immediately and cited
    CALLS.clear()
    app.chat_input[0].upload("more.md", b"Bananas are rich in potassium and grow in tropical climates.") \
        .set_value("what do the zorblax ship engines run on").run()
    assert not app.exception, app.exception
    assert len(svc.documents.list_documents(uid)) == 2
    assert "source: facts.txt" in CALLS[0][0].content

    # unsupported / empty file is reported, not crashed
    app.chat_input[0].upload("blank.txt", b"   ").run()
    assert not app.exception, app.exception
    assert any("No readable text" in e.value for e in app.error)
