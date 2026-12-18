import re

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

CALLS = []  # every list of messages the fake model received


class FakeChat(BaseChatModel):
    """Deterministic stand-in for Groq so tests never touch the network."""

    @property
    def _llm_type(self):
        return "fake"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        CALLS.append(messages)
        last = messages[-1].content
        if last.startswith("Extract durable personal facts"):
            user_msg = last.split("USER MESSAGE:", 1)[1].strip()
            m = re.search(r"\bI(?:'m| am) (.+?)[.!]?$", user_msg, re.IGNORECASE)
            text = f'["The user is {m.group(1)}."]' if m else "[]"
        else:
            text = f"Echo: {last}"
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])
