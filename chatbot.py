
import os
import uuid
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_chroma import Chroma
from langchain_community.embeddings import FastEmbedEmbeddings

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage
)

# -----------------------------------
# 1. Configuration
# -----------------------------------

load_dotenv()

st.set_page_config(
    page_title="AI Chat Assistant",
    page_icon="🤖",
    layout="wide"
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    st.error("GROQ_API_KEY not found. Please check your .env file.")
    st.stop()


# -----------------------------------
# 2. Initialize LLM
# -----------------------------------

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.7,
    api_key=GROQ_API_KEY
)


# -----------------------------------
# 3. Initialize Embeddings
# -----------------------------------

@st.cache_resource
def initialize_vectorstore():

    embeddings = FastEmbedEmbeddings(
        model_name="BAAI/bge-small-en-v1.5"
    )

    vectorstore = Chroma(
        collection_name="chat_history",
        embedding_function=embeddings,
        persist_directory="./chroma_db"
    )

    return vectorstore


vectorstore = initialize_vectorstore()


# -----------------------------------
# 4. Load Persistent Chat History
# -----------------------------------

def load_chat_history():

    data = vectorstore.get(
        where={"user_id": "local_user"},
        include=["documents", "metadatas"]
    )

    conversations = []

    for document, metadata in zip(
        data["documents"],
        data["metadatas"]
    ):

        conversations.append({
            "user": metadata.get("user_message", ""),
            "assistant": metadata.get("assistant_message", ""),
            "timestamp": metadata.get("timestamp", 0)
        })

    conversations.sort(
        key=lambda x: x["timestamp"]
    )

    return conversations


# -----------------------------------
# 5. Save Conversation to ChromaDB
# -----------------------------------

def save_conversation(user_message, assistant_message):

    timestamp = datetime.now().timestamp()

    conversation = (
        f"User: {user_message}\n"
        f"Assistant: {assistant_message}"
    )

    vectorstore.add_texts(
        texts=[conversation],
        metadatas=[{
            "user_id": "local_user",
            "user_message": user_message,
            "assistant_message": assistant_message,
            "timestamp": timestamp
        }],
        ids=[str(uuid.uuid4())]
    )


# -----------------------------------
# 6. Retrieve Relevant Memories
# -----------------------------------

def retrieve_memories(query):

    try:

        memories = vectorstore.similarity_search(
            query,
            k=4,
            filter={"user_id": "local_user"}
        )

        if not memories:
            return "No relevant previous conversations found."

        return "\n\n".join(
            memory.page_content
            for memory in memories
        )

    except Exception as e:

        st.warning(f"Memory retrieval issue: {e}")
        return "No previous memory available."


# -----------------------------------
# 7. Initialize Session State
# -----------------------------------

if "messages" not in st.session_state:

    history = load_chat_history()

    st.session_state.messages = []

    for conversation in history:

        st.session_state.messages.append({
            "role": "user",
            "content": conversation["user"]
        })

        st.session_state.messages.append({
            "role": "assistant",
            "content": conversation["assistant"]
        })


# -----------------------------------
# 8. Custom Professional UI
# -----------------------------------

st.markdown("""
<style>

.main {
    background-color: #0e1117;
}

.block-container {
    padding-top: 2rem;
    max-width: 1000px;
}

[data-testid="stSidebar"] {
    background-color: #161b22;
}

.chat-title {
    font-size: 32px;
    font-weight: 700;
    color: #ffffff;
}

.chat-subtitle {
    color: #9ca3af;
    font-size: 15px;
    margin-bottom: 25px;
}

div[data-testid="stChatMessage"] {
    border-radius: 14px;
    padding: 12px;
    margin-bottom: 12px;
}

.stChatInput {
    border-radius: 15px;
}

</style>
""", unsafe_allow_html=True)


# -----------------------------------
# 9. Sidebar
# -----------------------------------

with st.sidebar:

    st.markdown("## 🤖 AI Assistant")

    st.caption("Powered by LangChain + Groq + ChromaDB")

    st.divider()

    st.markdown("### Your Workspace")

    total_messages = len(st.session_state.messages)

    st.metric(
        "Messages in history",
        total_messages
    )

    st.metric(
        "Stored conversations",
        total_messages // 2
    )

    st.divider()

    if st.button("🗑️ Clear Chat & Memory", use_container_width=True):

        vectorstore.delete(
            where={"user_id": "local_user"}
        )

        st.session_state.messages = []

        st.rerun()

    st.divider()

    st.markdown("### About")

    st.caption(
        "Your conversations are stored locally "
        "using ChromaDB. Relevant previous chats "
        "are retrieved to provide contextual answers."
    )

    st.caption("Model: Groq GPT-OSS 20B")


# -----------------------------------
# 10. Main Chat Interface
# -----------------------------------

st.markdown(
    '<div class="chat-title">AI Chat Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="chat-subtitle">'
    'Ask anything. Your assistant can use relevant previous conversations.'
    '</div>',
    unsafe_allow_html=True
)


# Display previous conversations

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# -----------------------------------
# 11. User Input
# -----------------------------------

user_input = st.chat_input(
    "Message your AI assistant..."
)


if user_input:

    # Display user message

    with st.chat_message("user"):

        st.markdown(user_input)

    # Add to session state

    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    # Retrieve relevant memory

    relevant_memories = retrieve_memories(user_input)

    # Build system prompt

    system_prompt = f"""
    You are a helpful and intelligent AI assistant.

    Answer the user clearly and accurately.

    You have access to relevant previous conversations.

    Use these memories only when they are relevant.
    Do not assume that unrelated memories are facts about
    the current question.

    Previous conversation memories:

    {relevant_memories}
    """

    # Build conversation context

    conversation = [
        SystemMessage(content=system_prompt)
    ]

    # Include recent conversation messages

    recent_messages = st.session_state.messages[-11:-1]

    for message in recent_messages:

        if message["role"] == "user":

            conversation.append(
                HumanMessage(content=message["content"])
            )

        else:

            conversation.append(
                AIMessage(content=message["content"])
            )

    # Add current question

    conversation.append(
        HumanMessage(content=user_input)
    )

    # Generate response

    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            try:

                response = llm.invoke(conversation)

                answer = response.content

                st.markdown(answer)

                # Save assistant response

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

                # Store conversation in ChromaDB

                save_conversation(
                    user_input,
                    answer
                )

            except Exception as e:

                st.error(f"Something went wrong: {e}")

                st.session_state.messages.pop()
