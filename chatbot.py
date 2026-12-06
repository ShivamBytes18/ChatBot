
# # import os
# # import uuid
# # from datetime import datetime

# # import streamlit as st
# # from dotenv import load_dotenv

# # from langchain_groq import ChatGroq
# # from langchain_chroma import Chroma
# # from langchain_community.embeddings import FastEmbedEmbeddings

# # from langchain_core.messages import (
# #     SystemMessage,
# #     HumanMessage,
# #     AIMessage
# # )

# # # -----------------------------------
# # # 1. Configuration
# # # -----------------------------------

# # load_dotenv()

# # st.set_page_config(
# #     page_title="AI Chat Assistant",
# #     page_icon="🤖",
# #     layout="wide"
# # )

# # GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# # if not GROQ_API_KEY:
# #     st.error("GROQ_API_KEY not found. Please check your .env file.")
# #     st.stop()


# # # -----------------------------------
# # # 2. Initialize LLM
# # # -----------------------------------

# # llm = ChatGroq(
# #     model="openai/gpt-oss-20b",
# #     temperature=0.7,
# #     api_key=GROQ_API_KEY
# # )


# # # -----------------------------------
# # # 3. Initialize Embeddings
# # # -----------------------------------

# # @st.cache_resource
# # def initialize_vectorstore():

# #     embeddings = FastEmbedEmbeddings(
# #         model_name="BAAI/bge-small-en-v1.5"
# #     )

# #     vectorstore = Chroma(
# #         collection_name="chat_history",
# #         embedding_function=embeddings,
# #         persist_directory="./chroma_db"
# #     )

# #     return vectorstore


# # vectorstore = initialize_vectorstore()


# # # -----------------------------------
# # # 4. Load Persistent Chat History
# # # -----------------------------------

# # def load_chat_history():

# #     data = vectorstore.get(
# #         where={"user_id": "local_user"},
# #         include=["documents", "metadatas"]
# #     )

# #     conversations = []

# #     for document, metadata in zip(
# #         data["documents"],
# #         data["metadatas"]
# #     ):

# #         conversations.append({
# #             "user": metadata.get("user_message", ""),
# #             "assistant": metadata.get("assistant_message", ""),
# #             "timestamp": metadata.get("timestamp", 0)
# #         })

# #     conversations.sort(
# #         key=lambda x: x["timestamp"]
# #     )

# #     return conversations


# # # -----------------------------------
# # # 5. Save Conversation to ChromaDB
# # # -----------------------------------

# # def save_conversation(user_message, assistant_message):

# #     timestamp = datetime.now().timestamp()

# #     conversation = (
# #         f"User: {user_message}\n"
# #         f"Assistant: {assistant_message}"
# #     )

# #     vectorstore.add_texts(
# #         texts=[conversation],
# #         metadatas=[{
# #             "user_id": "local_user",
# #             "user_message": user_message,
# #             "assistant_message": assistant_message,
# #             "timestamp": timestamp
# #         }],
# #         ids=[str(uuid.uuid4())]
# #     )


# # # -----------------------------------
# # # 6. Retrieve Relevant Memories
# # # -----------------------------------

# # def retrieve_memories(query):

# #     try:

# #         memories = vectorstore.similarity_search(
# #             query,
# #             k=4,
# #             filter={"user_id": "local_user"}
# #         )

# #         if not memories:
# #             return "No relevant previous conversations found."

# #         return "\n\n".join(
# #             memory.page_content
# #             for memory in memories
# #         )

# #     except Exception as e:

# #         st.warning(f"Memory retrieval issue: {e}")
# #         return "No previous memory available."


# # # -----------------------------------
# # # 7. Initialize Session State
# # # -----------------------------------

# # if "messages" not in st.session_state:

# #     history = load_chat_history()

# #     st.session_state.messages = []

# #     for conversation in history:

# #         st.session_state.messages.append({
# #             "role": "user",
# #             "content": conversation["user"]
# #         })

# #         st.session_state.messages.append({
# #             "role": "assistant",
# #             "content": conversation["assistant"]
# #         })


# # # -----------------------------------
# # # 8. Custom Professional UI
# # # -----------------------------------

# # st.markdown("""
# # <style>

# # .main {
# #     background-color: #0e1117;
# # }

# # .block-container {
# #     padding-top: 2rem;
# #     max-width: 1000px;
# # }

# # [data-testid="stSidebar"] {
# #     background-color: #161b22;
# # }

# # .chat-title {
# #     font-size: 32px;
# #     font-weight: 700;
# #     color: #ffffff;
# # }

# # .chat-subtitle {
# #     color: #9ca3af;
# #     font-size: 15px;
# #     margin-bottom: 25px;
# # }

# # div[data-testid="stChatMessage"] {
# #     border-radius: 14px;
# #     padding: 12px;
# #     margin-bottom: 12px;
# # }

# # .stChatInput {
# #     border-radius: 15px;
# # }

# # </style>
# # """, unsafe_allow_html=True)


# # # -----------------------------------
# # # 9. Sidebar
# # # -----------------------------------

# # with st.sidebar:

# #     st.markdown("## 🤖 AI Assistant")

# #     st.caption("Powered by LangChain + Groq + ChromaDB")

# #     st.divider()

# #     st.markdown("### Your Workspace")

# #     total_messages = len(st.session_state.messages)

# #     st.metric(
# #         "Messages in history",
# #         total_messages
# #     )

# #     st.metric(
# #         "Stored conversations",
# #         total_messages // 2
# #     )

# #     st.divider()

# #     if st.button("🗑️ Clear Chat & Memory", use_container_width=True):

# #         vectorstore.delete(
# #             where={"user_id": "local_user"}
# #         )

# #         st.session_state.messages = []

# #         st.rerun()

# #     st.divider()

# #     st.markdown("### About")

# #     st.caption(
# #         "Your conversations are stored locally "
# #         "using ChromaDB. Relevant previous chats "
# #         "are retrieved to provide contextual answers."
# #     )

# #     st.caption("Model: Groq GPT-OSS 20B")


# # # -----------------------------------
# # # 10. Main Chat Interface
# # # -----------------------------------

# # st.markdown(
# #     '<div class="chat-title">AI Chat Assistant</div>',
# #     unsafe_allow_html=True
# # )

# # st.markdown(
# #     '<div class="chat-subtitle">'
# #     'Ask anything. Your assistant can use relevant previous conversations.'
# #     '</div>',
# #     unsafe_allow_html=True
# # )


# # # Display previous conversations

# # for message in st.session_state.messages:

# #     with st.chat_message(message["role"]):

# #         st.markdown(message["content"])


# # # -----------------------------------
# # # 11. User Input
# # # -----------------------------------

# # user_input = st.chat_input(
# #     "Message your AI assistant..."
# # )


# # if user_input:

# #     # Display user message

# #     with st.chat_message("user"):

# #         st.markdown(user_input)

# #     # Add to session state

# #     st.session_state.messages.append({
# #         "role": "user",
# #         "content": user_input
# #     })

# #     # Retrieve relevant memory

# #     relevant_memories = retrieve_memories(user_input)

# #     # Build system prompt

# #     system_prompt = f"""
# #     You are a helpful and intelligent AI assistant.

# #     Answer the user clearly and accurately.

# #     You have access to relevant previous conversations.

# #     Use these memories only when they are relevant.
# #     Do not assume that unrelated memories are facts about
# #     the current question.

# #     Previous conversation memories:

# #     {relevant_memories}
# #     """

# #     # Build conversation context

# #     conversation = [
# #         SystemMessage(content=system_prompt)
# #     ]

# #     # Include recent conversation messages

# #     recent_messages = st.session_state.messages[-11:-1]

# #     for message in recent_messages:

# #         if message["role"] == "user":

# #             conversation.append(
# #                 HumanMessage(content=message["content"])
# #             )

# #         else:

# #             conversation.append(
# #                 AIMessage(content=message["content"])
# #             )

# #     # Add current question

# #     conversation.append(
# #         HumanMessage(content=user_input)
# #     )

# #     # Generate response

# #     with st.chat_message("assistant"):

# #         with st.spinner("Thinking..."):

# #             try:

# #                 response = llm.invoke(conversation)

# #                 answer = response.content

# #                 st.markdown(answer)

# #                 # Save assistant response

# #                 st.session_state.messages.append({
# #                     "role": "assistant",
# #                     "content": answer
# #                 })

# #                 # Store conversation in ChromaDB

# #                 save_conversation(
# #                     user_input,
# #                     answer
# #                 )

# #             except Exception as e:

# #                 st.error(f"Something went wrong: {e}")

# #                 st.session_state.messages.pop()



# import os
# import json
# import uuid
# from datetime import datetime

# import streamlit as st
# from dotenv import load_dotenv
# from langchain_groq import ChatGroq
# from langchain_chroma import Chroma
# from langchain_community.embeddings import FastEmbedEmbeddings

# # ---------------- CONFIGURATION ----------------

# load_dotenv()

# st.set_page_config(
#     page_title="AI Chat Assistant",
#     page_icon="🤖",
#     layout="wide"
# )

# GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# GROQ_MODEL = "openai/gpt-oss-20b"

# CHROMA_DIR = "./chroma_db"
# SESSIONS_FILE = "chat_sessions.json"
# COLLECTION_NAME = "chat_history"

# if not GROQ_API_KEY:
#     st.error("GROQ_API_KEY not found. Please configure your .env file.")
#     st.stop()

# # ---------------- INITIALIZE MODELS ----------------

# @st.cache_resource
# def initialize_components():
#     embeddings = FastEmbedEmbeddings(
#         model_name="BAAI/bge-small-en-v1.5"
#     )

#     vectorstore = Chroma(
#         collection_name=COLLECTION_NAME,
#         embedding_function=embeddings,
#         persist_directory=CHROMA_DIR
#     )

#     llm = ChatGroq(
#         model=GROQ_MODEL,
#         temperature=0.7,
#         api_key=GROQ_API_KEY
#     )

#     return vectorstore, llm


# vectorstore, llm = initialize_components()

# # ---------------- SESSION STORAGE ----------------

# def load_sessions():
#     if os.path.exists(SESSIONS_FILE):
#         try:
#             with open(SESSIONS_FILE, "r", encoding="utf-8") as file:
#                 return json.load(file)
#         except (json.JSONDecodeError, OSError):
#             return {}

#     return {}


# def save_sessions():
#     with open(SESSIONS_FILE, "w", encoding="utf-8") as file:
#         json.dump(st.session_state.sessions, file, indent=4)


# def create_session():
#     session_id = str(uuid.uuid4())

#     st.session_state.sessions[session_id] = {
#         "title": "New Chat",
#         "created_at": datetime.now().isoformat()
#     }

#     save_sessions()
#     return session_id


# def delete_session(session_id):
#     vectorstore.delete(
#         where={"session_id": session_id}
#     )

#     st.session_state.sessions.pop(session_id, None)
#     save_sessions()

#     if not st.session_state.sessions:
#         st.session_state.selected_session = create_session()
#     else:
#         st.session_state.selected_session = next(
#             iter(st.session_state.sessions)
#         )


# # ---------------- LOAD CHAT HISTORY ----------------

# def get_chat_history(session_id):
#     result = vectorstore.get(
#         where={"session_id": session_id},
#         include=["metadatas"]
#     )

#     conversations = []

#     for metadata in result.get("metadatas", []):
#         conversations.append({
#             "user": metadata["user_message"],
#             "assistant": metadata["assistant_message"],
#             "timestamp": metadata["timestamp"]
#         })

#     conversations.sort(key=lambda item: item["timestamp"])

#     return conversations


# # ---------------- SAVE CONVERSATION ----------------

# def save_conversation(session_id, user_message, assistant_message):
#     timestamp = datetime.now().isoformat()

#     document = (
#         f"User: {user_message}\n"
#         f"Assistant: {assistant_message}"
#     )

#     vectorstore.add_texts(
#         texts=[document],
#         metadatas=[{
#             "session_id": session_id,
#             "user_message": user_message,
#             "assistant_message": assistant_message,
#             "timestamp": timestamp
#         }],
#         ids=[str(uuid.uuid4())]
#     )


# # ---------------- GENERATE RESPONSE ----------------

# def generate_response(session_id, question):
#     relevant_docs = vectorstore.similarity_search(
#         question,
#         k=4,
#         filter={"session_id": session_id}
#     )

#     relevant_context = "\n\n".join(
#         doc.page_content for doc in relevant_docs
#     )

#     history = get_chat_history(session_id)

#     recent_history = history[-5:]

#     conversation_context = ""

#     for item in recent_history:
#         conversation_context += (
#             f"User: {item['user']}\n"
#             f"Assistant: {item['assistant']}\n"
#         )

#     prompt = f"""
# You are a helpful and intelligent AI assistant.

# Use the conversation history and retrieved context when relevant.
# If the context does not contain the answer, answer using your
# general knowledge. Do not invent personal information.

# PREVIOUS CONVERSATION:
# {conversation_context}

# RELEVANT PAST CONVERSATIONS:
# {relevant_context}

# CURRENT USER QUESTION:
# {question}

# Provide a clear and useful answer.
# """

#     response = llm.invoke(prompt)

#     return response.content


# # ---------------- INITIALIZE STREAMLIT STATE ----------------

# if "sessions" not in st.session_state:
#     st.session_state.sessions = load_sessions()

# if "selected_session" not in st.session_state:
#     st.session_state.selected_session = None

# if not st.session_state.sessions:
#     st.session_state.selected_session = create_session()
# elif st.session_state.selected_session not in st.session_state.sessions:
#     st.session_state.selected_session = next(
#         iter(st.session_state.sessions)
#     )


# # ---------------- CUSTOM CSS ----------------

# st.markdown("""
# <style>
# .stApp {
#     background-color: #0e1117;
# }

# section[data-testid="stSidebar"] {
#     background-color: #161b22;
# }

# .main-title {
#     font-size: 32px;
#     font-weight: 700;
#     text-align: center;
#     margin-bottom: 5px;
# }

# .subtitle {
#     text-align: center;
#     color: #9ca3af;
#     margin-bottom: 25px;
# }

# div[data-testid="stChatMessage"] {
#     border-radius: 12px;
#     padding: 10px;
# }

# .stButton button {
#     border-radius: 9px;
# }
# </style>
# """, unsafe_allow_html=True)


# # ---------------- SIDEBAR ----------------

# with st.sidebar:

#     st.title("🤖 AI Assistant")
#     st.caption("Your personal conversational AI")

#     st.divider()

#     if st.button("＋ New Chat", use_container_width=True):
#         st.session_state.selected_session = create_session()
#         st.rerun()

#     st.subheader("Your Conversations")

#     session_ids = list(st.session_state.sessions.keys())

#     selected_id = st.session_state.selected_session

#     selected_session = st.selectbox(
#         "Select a conversation",
#         options=session_ids,
#         index=session_ids.index(selected_id),
#         format_func=lambda sid: st.session_state.sessions[sid]["title"],
#         key="session_selector"
#     )

#     if selected_session != st.session_state.selected_session:
#         st.session_state.selected_session = selected_session
#         st.rerun()

#     st.divider()

#     st.subheader("Manage Chat")

#     current_title = st.session_state.sessions[
#         st.session_state.selected_session
#     ]["title"]

#     new_title = st.text_input(
#         "Rename conversation",
#         value=current_title,
#         key=f"rename_{st.session_state.selected_session}"
#     )

#     if st.button("Save Name", use_container_width=True):
#         if new_title.strip():
#             st.session_state.sessions[
#                 st.session_state.selected_session
#             ]["title"] = new_title.strip()

#             save_sessions()
#             st.rerun()

#     if st.button(
#         "🗑 Delete Current Chat",
#         use_container_width=True
#     ):
#         delete_session(st.session_state.selected_session)
#         st.rerun()

#     st.divider()

#     st.caption(f"Total conversations: {len(st.session_state.sessions)}")
#     st.caption("Powered by Groq + LangChain + ChromaDB")


# # ---------------- MAIN CHAT INTERFACE ----------------

# st.markdown(
#     '<div class="main-title">AI Chat Assistant</div>',
#     unsafe_allow_html=True
# )

# st.markdown(
#     '<div class="subtitle">Ask anything. Your conversations are saved separately.</div>',
#     unsafe_allow_html=True
# )

# active_session = st.session_state.selected_session

# history = get_chat_history(active_session)

# # Display previous messages

# for item in history:
#     with st.chat_message("user"):
#         st.markdown(item["user"])

#     with st.chat_message("assistant"):
#         st.markdown(item["assistant"])


# # ---------------- USER INPUT ----------------

# user_input = st.chat_input("Message your AI assistant...")

# if user_input:

#     with st.chat_message("user"):
#         st.markdown(user_input)

#     with st.chat_message("assistant"):

#         with st.spinner("Thinking..."):
#             try:
#                 answer = generate_response(
#                     active_session,
#                     user_input
#                 )

#                 st.markdown(answer)

#                 save_conversation(
#                     active_session,
#                     user_input,
#                     answer
#                 )

#                 # Automatically name a new conversation
#                 if st.session_state.sessions[active_session]["title"] == "New Chat":
#                     st.session_state.sessions[active_session]["title"] = (
#                         user_input[:35] + ("..." if len(user_input) > 35 else "")
#                     )
#                     save_sessions()

#             except Exception as error:
#                 st.error(f"Something went wrong: {error}")



import os
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_chroma import Chroma
from langchain_community.embeddings import FastEmbedEmbeddings

from database import init_db, SessionLocal
from models import ChatSession, Message
from auth import signup, login, logout


# =====================================================
# 1. CONFIGURATION
# =====================================================

load_dotenv()

st.set_page_config(
    page_title="AI Chat Assistant",
    page_icon="🤖",
    layout="wide"
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "openai/gpt-oss-20b"

CHROMA_DIR = "./chroma_db"
COLLECTION_NAME = "chat_history"

if not GROQ_API_KEY:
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
        .auth-title {
            text-align: center;
            font-size: 34px;
            font-weight: 700;
            margin-top: 60px;
        }

        .auth-subtitle {
            text-align: center;
            color: #9ca3af;
            margin-bottom: 30px;
        }
        </style>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="auth-title">🤖 AI Chat Assistant</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="auth-subtitle">Your personal AI workspace</div>',
        unsafe_allow_html=True
    )

    _, center, _ = st.columns([1, 1.4, 1])

    with center:

        login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

        with login_tab:

            with st.form("login_form"):

                st.subheader("Welcome Back")

                email = st.text_input("Email")
                password = st.text_input(
                    "Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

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
                password = st.text_input(
                    "Create Password",
                    type="password"
                )
                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

                if submitted:

                    if password != confirm_password:
                        st.error("Passwords do not match.")

                    else:
                        try:
                            success, result = signup(
                                name,
                                email,
                                password
                            )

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
# 3. INITIALIZE AI COMPONENTS
# =====================================================

@st.cache_resource
def initialize_components():

    embeddings = FastEmbedEmbeddings(
        model_name="BAAI/bge-small-en-v1.5"
    )

    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR
    )

    llm = ChatGroq(
        model=GROQ_MODEL,
        temperature=0.7,
        api_key=GROQ_API_KEY
    )

    return vectorstore, llm


try:
    vectorstore, llm = initialize_components()
except Exception as error:
    st.error(f"AI initialization failed: {error}")
    st.stop()


# =====================================================
# 4. DATABASE OPERATIONS
# =====================================================

def create_chat_session(user_id):

    db = SessionLocal()

    try:
        chat = ChatSession(
            user_id=user_id,
            title="New Chat"
        )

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
        sessions = (
            db.query(ChatSession)
            .filter_by(user_id=user_id)
            .order_by(ChatSession.updated_at.desc())
            .all()
        )

        return [
            {
                "id": chat.id,
                "title": chat.title
            }
            for chat in sessions
        ]

    finally:
        db.close()


def get_chat_history(user_id, session_id):

    db = SessionLocal()

    try:
        chat = (
            db.query(ChatSession)
            .filter_by(
                id=session_id,
                user_id=user_id
            )
            .first()
        )

        if not chat:
            return []

        messages = (
            db.query(Message)
            .filter_by(session_id=session_id)
            .order_by(Message.created_at.asc())
            .all()
        )

        return [
            {
                "role": message.role,
                "content": message.content
            }
            for message in messages
        ]

    finally:
        db.close()


def save_exchange(
    user_id,
    session_id,
    user_message,
    assistant_message
):

    db = SessionLocal()

    try:
        chat = (
            db.query(ChatSession)
            .filter_by(
                id=session_id,
                user_id=user_id
            )
            .first()
        )

        if not chat:
            raise ValueError("Chat session not found.")

        db.add_all([
            Message(
                session_id=session_id,
                role="user",
                content=user_message
            ),
            Message(
                session_id=session_id,
                role="assistant",
                content=assistant_message
            )
        ])

        if chat.title == "New Chat":
            chat.title = (
                user_message[:35]
                + ("..." if len(user_message) > 35 else "")
            )

        chat.updated_at = datetime.utcnow()

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def rename_chat(user_id, session_id, new_title):

    db = SessionLocal()

    try:
        chat = (
            db.query(ChatSession)
            .filter_by(
                id=session_id,
                user_id=user_id
            )
            .first()
        )

        if not chat:
            return False

        chat.title = new_title
        chat.updated_at = datetime.utcnow()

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
        chat = (
            db.query(ChatSession)
            .filter_by(
                id=session_id,
                user_id=user_id
            )
            .first()
        )

        if not chat:
            return False

        # Remove only this user's memory for this session.
        try:
            vectorstore.delete(
                where={
                    "$and": [
                        {"user_id": user_id},
                        {"session_id": session_id}
                    ]
                }
            )
        except Exception as error:
            st.warning(f"Could not delete vector memory: {error}")

        db.delete(chat)
        db.commit()

        return True

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# =====================================================
# 5. CHROMADB MEMORY
# =====================================================

def retrieve_memories(user_id, session_id, question):

    try:
        memories = vectorstore.similarity_search(
            question,
            k=4,
            filter={
                "$and": [
                    {"user_id": user_id},
                    {"session_id": session_id}
                ]
            }
        )

        if not memories:
            return ""

        return "\n\n".join(
            memory.page_content
            for memory in memories
        )

    except Exception as error:
        st.warning(f"Memory retrieval issue: {error}")
        return ""


def save_memory(
    user_id,
    session_id,
    user_message,
    assistant_message
):

    conversation = (
        f"User: {user_message}\n"
        f"Assistant: {assistant_message}"
    )

    vectorstore.add_texts(
        texts=[conversation],
        metadatas=[{
            "user_id": user_id,
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat()
        }]
    )


# =====================================================
# 6. GENERATE AI RESPONSE
# =====================================================

def generate_response(user_id, session_id, question):

    relevant_memories = retrieve_memories(
        user_id,
        session_id,
        question
    )

    history = get_chat_history(
        user_id,
        session_id
    )

    recent_history = history[-10:]

    conversation_context = ""

    for message in recent_history:
        conversation_context += (
            f"{message['role'].upper()}: "
            f"{message['content']}\n"
        )

    prompt = f"""
You are a helpful and intelligent AI assistant.

Answer the user's question clearly and accurately.

Use the recent conversation and retrieved memories
when they are relevant.

Do not invent personal information.

RECENT CONVERSATION:
{conversation_context}

RELEVANT MEMORIES:
{relevant_memories}

CURRENT USER QUESTION:
{question}

Provide a clear and useful answer.
"""

    response = llm.invoke(prompt)

    return response.content


# =====================================================
# 7. INITIALIZE USER CHAT STATE
# =====================================================

user_id = st.session_state.user["id"]

if "selected_session" not in st.session_state:

    st.session_state.selected_session = None

sessions = get_user_sessions(user_id)

if not sessions:

    new_id = create_chat_session(user_id)
    st.session_state.selected_session = new_id

    sessions = get_user_sessions(user_id)

session_ids = [session["id"] for session in sessions]

if st.session_state.selected_session not in session_ids:

    st.session_state.selected_session = sessions[0]["id"]


# =====================================================
# 8. CUSTOM UI
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #0e1117;
}

section[data-testid="stSidebar"] {
    background-color: #161b22;
}

.main-title {
    font-size: 32px;
    font-weight: 700;
    text-align: center;
    margin-bottom: 5px;
}

.subtitle {
    text-align: center;
    color: #9ca3af;
    margin-bottom: 25px;
}

div[data-testid="stChatMessage"] {
    border-radius: 12px;
    padding: 10px;
}

.stButton button {
    border-radius: 9px;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 9. SIDEBAR
# =====================================================

with st.sidebar:

    st.title("🤖 AI Assistant")

    st.write(f"Welcome, {st.session_state.user['name']}")

    st.caption(st.session_state.user["email"])

    if st.button("Logout", use_container_width=True):

        logout()
        st.rerun()

    st.divider()

    if st.button("＋ New Chat", use_container_width=True):

        new_id = create_chat_session(user_id)

        st.session_state.selected_session = new_id
        st.session_state.chat_selector = new_id

        st.rerun()

    st.subheader("Your Conversations")

    sessions = get_user_sessions(user_id)

    session_ids = [session["id"] for session in sessions]

    titles = {
        session["id"]: session["title"]
        for session in sessions
    }

    selected_id = st.session_state.selected_session

    selected_session = st.selectbox(
        "Select a conversation",
        options=session_ids,
        index=session_ids.index(selected_id),
        format_func=lambda sid: titles[sid],
        key="chat_selector"
    )

    st.session_state.selected_session = selected_session

    st.divider()

    st.subheader("Manage Chat")

    current_title = titles[selected_session]

    new_title = st.text_input(
        "Rename conversation",
        value=current_title,
        key=f"rename_{selected_session}"
    )

    if st.button("Save Name", use_container_width=True):

        if new_title.strip():

            rename_chat(
                user_id,
                selected_session,
                new_title.strip()
            )

            st.rerun()

    if st.button(
        "🗑 Delete Current Chat",
        use_container_width=True
    ):

        delete_chat(user_id, selected_session)

        remaining_sessions = get_user_sessions(user_id)

        if remaining_sessions:
            st.session_state.selected_session = remaining_sessions[0]["id"]
        else:
            st.session_state.selected_session = create_chat_session(user_id)

        st.session_state.pop("chat_selector", None)

        st.rerun()

    st.divider()

    st.caption(f"Total conversations: {len(sessions)}")

    st.caption("Powered by Groq + LangChain + ChromaDB + MySQL")


# =====================================================
# 10. MAIN CHAT INTERFACE
# =====================================================

st.markdown(
    '<div class="main-title">AI Chat Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Ask anything. Your conversations are saved securely.'
    '</div>',
    unsafe_allow_html=True
)

active_session = st.session_state.selected_session

history = get_chat_history(
    user_id,
    active_session
)

for message in history:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# =====================================================
# 11. USER INPUT
# =====================================================

user_input = st.chat_input("Message your AI assistant...")

if user_input:

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            try:

                answer = generate_response(
                    user_id,
                    active_session,
                    user_input
                )

                st.markdown(answer)

                # Save permanent chat history in MySQL.
                save_exchange(
                    user_id,
                    active_session,
                    user_input,
                    answer
                )

                # Save semantic memory in ChromaDB.
                try:
                    save_memory(
                        user_id,
                        active_session,
                        user_input,
                        answer
                    )
                except Exception as memory_error:
                    st.warning(
                        f"Chat saved, but memory storage failed: {memory_error}"
                    )

            except Exception as error:

                st.error(f"Something went wrong: {error}")
