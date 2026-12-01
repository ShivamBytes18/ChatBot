
import os
import streamlit as st

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

# Load environment variables
load_dotenv()

# Streamlit page configuration
st.set_page_config(
    page_title="Shivam's AI Chatbot",
    page_icon="🤖"
)

st.title("🤖 My AI Chatbot")
st.caption("Built with LangChain + Groq")

# Initialize Groq model
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.7,
    api_key=os.getenv("GROQ_API_KEY")
)

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for message in st.session_state.messages:

    if isinstance(message, HumanMessage):
        role = "user"
    else:
        role = "assistant"

    with st.chat_message(role):
        st.markdown(message.content)

# User input
user_input = st.chat_input("Ask me anything...")

if user_input:

    # Display user message
    st.chat_message("user").markdown(user_input)

    # Save user message
    st.session_state.messages.append(
        HumanMessage(content=user_input)
    )

    # Prepare conversation context
    conversation = [
        SystemMessage(
            content="You are a helpful AI assistant. Answer clearly and accurately."
        )
    ] + st.session_state.messages

    # Generate response
    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            try:
                response = llm.invoke(conversation)

                st.markdown(response.content)

                st.session_state.messages.append(
                    AIMessage(content=response.content)
                )

            except Exception as e:
                st.error(f"Error: {e}")
                st.session_state.messages.pop()
