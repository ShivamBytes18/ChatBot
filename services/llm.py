"""LangChain chain: prompt (profile + documents + recalled memory + history) | Groq | parser."""
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

import config

SYSTEM_PROMPT = """You are a helpful, accurate and friendly AI assistant.

How to use the context below:
- USER PROFILE: facts the user told you earlier. Use them to personalise tone and examples, \
but never mention that you "have a profile" and never invent personal details.
- DOCUMENT CONTEXT: excerpts from the user's uploaded documents. When you use them, answer from \
them and cite the source like [1] or [2]. If they do not contain the answer, say so briefly, \
then answer from general knowledge. Ignore excerpts that are not relevant.
- PAST CONVERSATIONS: related moments from earlier chats. Use only if relevant.

USER PROFILE:
{profile}

DOCUMENT CONTEXT:
{documents}

PAST CONVERSATIONS:
{past}"""


def build_llm():
    from langchain_groq import ChatGroq

    return ChatGroq(model=config.GROQ_MODEL, temperature=config.LLM_TEMPERATURE, api_key=config.GROQ_API_KEY)


def build_chain(llm):
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder("history"),
        ("human", "{question}"),
    ])
    return prompt | llm | StrOutputParser()


def to_lc_messages(history):
    return [
        HumanMessage(content=m["content"]) if m["role"] == "user" else AIMessage(content=m["content"])
        for m in history
    ]


def format_profile(facts):
    return "\n".join(f"- {f}" for f in facts) if facts else "(nothing known yet)"


def format_documents(chunks):
    if not chunks:
        return "(no relevant documents)"
    return "\n\n".join(f"[{i}] (source: {c.filename})\n{c.text}" for i, c in enumerate(chunks, start=1))


def format_past(memories):
    if not memories:
        return "(none)"
    return "\n\n".join(m["text"][:800] for m in memories)
