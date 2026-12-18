import time

import streamlit as st

import config
from auth import login, logout, signup
from database import init_db
from services import chat_store, llm as llm_module
from services.container import build_services
from services.documents import IngestError


# =====================================================
# 1. CONFIGURATION
# =====================================================

st.set_page_config(page_title="AI Chat Assistant", page_icon="🤖", layout="wide")

if not config.GROQ_API_KEY:
    st.error("GROQ_API_KEY not found. Check your .env file.")
    st.stop()

try:
    init_db()
except Exception as error:
    st.error(f"Database initialization failed: {error}")
    st.stop()


# =====================================================
# 2. AUTHENTICATION
# =====================================================

def authentication_page():

    st.markdown("""
        <style>
        .auth-title { text-align: center; font-size: 34px; font-weight: 700; margin-top: 60px; }
        .auth-subtitle { text-align: center; color: #9ca3af; margin-bottom: 30px; }
        </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="auth-title">🤖 AI Chat Assistant</div>', unsafe_allow_html=True)
    st.markdown('<div class="auth-subtitle">Your personal AI workspace</div>', unsafe_allow_html=True)

    _, center, _ = st.columns([1, 1.4, 1])

    with center:
        login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

        with login_tab:
            with st.form("login_form"):
                st.subheader("Welcome Back")
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Login", use_container_width=True)

                if submitted:
                    try:
                        success, result = login(email, password)
                        if success:
                            st.session_state.user = result
                            st.rerun()
                        else:
                            st.error(result)
                    except Exception as error:
                        st.error(f"Login failed: {error}")

        with signup_tab:
            with st.form("signup_form"):
                st.subheader("Create Your Account")
                name = st.text_input("Full Name")
                email = st.text_input("Email Address")
                password = st.text_input("Create Password", type="password")
                confirm_password = st.text_input("Confirm Password", type="password")
                submitted = st.form_submit_button("Create Account", use_container_width=True)

                if submitted:
                    if password != confirm_password:
                        st.error("Passwords do not match.")
                    else:
                        try:
                            success, result = signup(name, email, password)
                            if success:
                                st.session_state.user = result
                                st.success("Account created!")
                                st.rerun()
                            else:
                                st.error(result)
                        except Exception as error:
                            st.error(f"Signup failed: {error}")


if "user" not in st.session_state:
    authentication_page()
    st.stop()


# =====================================================
# 3. INITIALIZE AI COMPONENTS (cached once per server)
# =====================================================

@st.cache_resource(show_spinner="Loading embedding model and vector store...")
def get_services():
    return build_services()


try:
    svc = get_services()
except Exception as error:
    st.error(f"AI initialization failed: {error}")
    st.stop()


# =====================================================
# 4. CONTEXT BUILDING + RESPONSE GENERATION
# =====================================================

def build_inputs(user_id, session_id, question, use_docs, use_memory):
    """Gather profile facts, document chunks, recalled memories and recent history."""

    history = chat_store.get_chat_history(user_id, session_id, limit=config.HISTORY_WINDOW)

    retrieval = svc.retriever.search(user_id, question) if use_docs else None
    chunks = retrieval.chunks if retrieval else []

    facts, memories = [], []
    if use_memory:
        facts = svc.facts.relevant_facts(user_id, question)
        memories = svc.memory.recall(
            user_id, session_id, question,
            recent_texts=[m["content"] for m in history],
        )

    inputs = {
        "profile": llm_module.format_profile(facts),
        "documents": llm_module.format_documents(chunks),
        "past": llm_module.format_past(memories),
        "history": llm_module.to_lc_messages(history),
        "question": question,
    }
    return inputs, retrieval, memories, facts


def remember_in_background(user_id, session_id, question, answer):
    """Vector memory + fact extraction run after the answer is on screen."""
    svc.worker.submit(svc.memory.save_exchange, user_id, session_id, question, answer)
    svc.worker.submit(svc.facts.learn_from, user_id, session_id, question)


# =====================================================
# 5. INITIALIZE USER CHAT STATE
# =====================================================

user_id = st.session_state.user["id"]

st.session_state.setdefault("selected_session", None)
st.session_state.setdefault("uploader_key", 0)
st.session_state.setdefault("flash", [])

sessions = chat_store.get_user_sessions(user_id)

if not sessions:
    st.session_state.selected_session = chat_store.create_chat_session(user_id)
    sessions = chat_store.get_user_sessions(user_id)

session_ids = [s["id"] for s in sessions]

if st.session_state.selected_session not in session_ids:
    st.session_state.selected_session = sessions[0]["id"]


# =====================================================
# 6. CUSTOM UI
# =====================================================

st.markdown("""
<style>
.stApp { background-color: #0e1117; }
section[data-testid="stSidebar"] { background-color: #161b22; }
.main-title { font-size: 32px; font-weight: 700; text-align: center; margin-bottom: 5px; }
.subtitle { text-align: center; color: #9ca3af; margin-bottom: 25px; }
div[data-testid="stChatMessage"] { border-radius: 12px; padding: 10px; }
.stButton button { border-radius: 9px; }
</style>
""", unsafe_allow_html=True)


# =====================================================
# 7. SIDEBAR
# =====================================================

with st.sidebar:

    st.title("🤖 AI Assistant")
    st.write(f"Welcome, {st.session_state.user['name']}")
    st.caption(st.session_state.user["email"])

    if st.button("Logout", use_container_width=True):
        logout()
        st.rerun()

    st.divider()

    for level, text in st.session_state.flash:
        getattr(st, level)(text)
    st.session_state.flash = []

    if st.button("＋ New Chat", use_container_width=True):
        new_id = chat_store.create_chat_session(user_id)
        st.session_state.selected_session = new_id
        st.session_state.chat_selector = new_id
        st.rerun()

    st.subheader("Your Conversations")

    sessions = chat_store.get_user_sessions(user_id)
    session_ids = [s["id"] for s in sessions]
    titles = {s["id"]: s["title"] for s in sessions}

    selected_session = st.selectbox(
        "Select a conversation",
        options=session_ids,
        index=session_ids.index(st.session_state.selected_session),
        format_func=lambda sid: titles[sid],
        key="chat_selector",
    )
    st.session_state.selected_session = selected_session

    st.divider()
    st.subheader("Manage Chat")

    new_title = st.text_input(
        "Rename conversation", value=titles[selected_session], key=f"rename_{selected_session}"
    )

    if st.button("Save Name", use_container_width=True):
        if new_title.strip():
            chat_store.rename_chat(user_id, selected_session, new_title.strip())
            st.rerun()

    if st.button("🗑 Delete Current Chat", use_container_width=True):
        try:
            svc.memory.delete_session(user_id, selected_session)
        except Exception as error:
            st.warning(f"Could not delete vector memory: {error}")
        chat_store.delete_chat(user_id, selected_session)

        remaining = chat_store.get_user_sessions(user_id)
        st.session_state.selected_session = (
            remaining[0]["id"] if remaining else chat_store.create_chat_session(user_id)
        )
        st.session_state.pop("chat_selector", None)
        st.rerun()

    st.divider()

    # ---------- Knowledge base (RAG) ----------
    with st.expander("📄 Knowledge base (RAG)"):

        uploads = st.file_uploader(
            "Upload PDF, DOCX, TXT or MD",
            type=[e.lstrip(".") for e in config.ALLOWED_EXTENSIONS],
            accept_multiple_files=True,
            key=f"uploader_{st.session_state.uploader_key}",
        )

        if uploads and st.button("Add to knowledge base", use_container_width=True):
            with st.spinner("Chunking and embedding..."):
                for upload in uploads:
                    try:
                        info = svc.documents.ingest_file(user_id, upload.name, upload.getvalue())
                        st.session_state.flash.append(
                            ("success", f"{info['filename']}: {info['chunks']} chunks indexed")
                        )
                    except IngestError as error:
                        st.session_state.flash.append(("error", str(error)))
                    except Exception as error:
                        st.session_state.flash.append(("error", f"{upload.name}: {error}"))
            st.session_state.uploader_key += 1
            st.rerun()

        docs = svc.documents.list_documents(user_id)
        if not docs:
            st.caption("No documents yet. Upload files and ask questions about them.")
        for doc in docs:
            left, right = st.columns([5, 1])
            left.markdown(f"**{doc['filename']}**")
            left.caption(f"{doc['chunks']} chunks · {doc['tokens']:,} tokens")
            if right.button("🗑", key=f"deldoc_{doc['id']}"):
                svc.documents.delete_document(user_id, doc["id"])
                st.rerun()

    # ---------- Memory & personalization ----------
    with st.expander("🧠 Memory & personalization"):

        use_docs = st.toggle("Search my documents", value=True, key="use_docs")
        use_memory = st.toggle("Use long-term memory", value=True, key="use_memory")

        st.caption("What I remember about you:")
        facts = svc.facts.list_facts(user_id)
        if not facts:
            st.caption("Nothing yet. Tell me about yourself, e.g. “I'm preparing for GATE”.")
        for fact in facts:
            left, right = st.columns([5, 1])
            left.write(fact["fact"])
            if right.button("✕", key=f"delfact_{fact['id']}"):
                svc.facts.delete_fact(user_id, fact["id"])
                st.rerun()
        if facts and st.button("Forget everything about me", use_container_width=True):
            svc.facts.clear(user_id)
            st.rerun()

    st.divider()
    st.caption(f"Total conversations: {len(sessions)}")
    st.caption("Powered by Groq + LangChain + ChromaDB + FastEmbed + MySQL")


# =====================================================
# 8. MAIN CHAT INTERFACE
# =====================================================

st.markdown('<div class="main-title">AI Chat Assistant</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">Ask anything. Your conversations are saved securely.</div>',
    unsafe_allow_html=True,
)

active_session = st.session_state.selected_session

for message in chat_store.get_chat_history(user_id, active_session):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# =====================================================
# 9. USER INPUT
# =====================================================

def show_sources(retrieval):
    if not retrieval or not retrieval.chunks:
        return
    within = retrieval.latency_ms <= config.LATENCY_BUDGET_MS
    with st.expander(
        f"📚 {len(retrieval.chunks)} source(s) · retrieved in {retrieval.latency_ms:.0f} ms "
        f"{'✅' if within else '⚠️'}"
    ):
        for i, chunk in enumerate(retrieval.chunks, start=1):
            sim = f"{chunk.dense_similarity:.2f}" if chunk.dense_similarity is not None else "–"
            bm = f"{chunk.bm25_score:.1f}" if chunk.bm25_score is not None else "–"
            st.markdown(f"**[{i}] {chunk.filename}** · chunk {chunk.chunk_index} · cosine {sim} · BM25 {bm}")
            st.caption(chunk.text[:400] + ("..." if len(chunk.text) > 400 else ""))
        st.caption("Stage timings (ms): " + ", ".join(f"{k} {v}" for k, v in retrieval.timings_ms.items()))


def ingest_attachments(files):
    """Index files attached in the chat box. Returns (list of success lines, list of error lines)."""
    done, failed = [], []
    for f in files:
        try:
            info = svc.documents.ingest_file(user_id, f.name, f.getvalue())
            done.append(f"{info['filename']} ({info['chunks']} chunks)")
        except IngestError as error:
            failed.append(str(error))
        except Exception as error:
            failed.append(f"{f.name}: {error}")
    return done, failed


prompt = st.chat_input(
    "Message your AI assistant... (use 📎 to attach files)",
    accept_file="multiple",
    file_type=[e.lstrip(".") for e in config.ALLOWED_EXTENSIONS],
)

if prompt:

    user_input = (prompt.text or "").strip()
    attachments = list(prompt.files or [])
    attach_note = "".join(f"📎 {f.name}\n" for f in attachments)

    with st.chat_message("user"):
        if attach_note:
            st.markdown(attach_note)
        if user_input:
            st.markdown(user_input)

    with st.chat_message("assistant"):
        try:
            # 1) Index any attached files first so they are searchable for this very message.
            if attachments:
                with st.spinner("Reading and indexing your files..."):
                    done, failed = ingest_attachments(attachments)
                if done:
                    st.success("Added to your knowledge base: " + ", ".join(done))
                for line in failed:
                    st.error(line)

            if not user_input:
                # Files only: confirm and stop (no LLM call needed).
                if attachments:
                    summary = (
                        "Added to your knowledge base: " + ", ".join(done) + ". Ask me anything about them."
                        if done else "I couldn't read the attached file(s)."
                    )
                    st.markdown("Ask me anything about them." if done else summary)
                    chat_store.save_exchange(user_id, active_session, attach_note.strip(), summary)
                st.stop()

            # 2) Normal chat turn (documents are searched automatically).
            with st.spinner("Searching memory and documents..."):
                inputs, retrieval, memories, facts_used = build_inputs(
                    user_id, active_session, user_input,
                    st.session_state.get("use_docs", True),
                    st.session_state.get("use_memory", True),
                )

            answer = st.write_stream(svc.chain.stream(inputs))

            show_sources(retrieval)
            if memories or facts_used:
                st.caption(
                    f"🧠 Used {len(facts_used)} profile fact(s) and {len(memories)} recalled conversation(s)"
                )

            # Permanent chat history in MySQL (synchronous, so a refresh never loses it).
            stored_question = (attach_note + user_input).strip()
            chat_store.save_exchange(user_id, active_session, stored_question, answer)

            # Semantic memory + personalization happen in the background.
            if st.session_state.get("use_memory", True):
                remember_in_background(user_id, active_session, user_input, answer)

        except Exception as error:
            st.error(f"Something went wrong: {error}")
