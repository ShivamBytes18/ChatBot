# Designing Memory for Conversational Chatbots

A chatbot without memory treats every message as a stranger's. Good assistants combine several kinds of memory, each with a different lifetime and storage technology.

## Short-term memory

Short-term memory is the recent conversation, normally the last ten messages or so, sent to the language model as chat turns. It is cheap and exact. Its limits are the model's context window and cost: sending the entire history of a long chat wastes tokens and eventually overflows the window. Truncating to a sliding window is the simplest remedy, and summarising older turns is the next step.

## Long-term semantic memory

Long-term memory stores past exchanges as embeddings in a vector database. When a new question arrives, the system searches for earlier moments that are semantically similar, even if they happened in a different chat weeks ago. Retrieved memories are filtered by a similarity threshold, and exchanges already present in the short-term window are skipped to avoid duplicates. Every record carries the user id so that memories are strictly isolated between accounts.

## Profile memory for personalisation

Profile memory stores durable facts about the user, such as their profession, goals, preferred programming language or the way they like explanations. A lightweight language model call extracts these facts from messages that contain self-disclosure cues like "I am" or "my". Facts are stored as short sentences, deduplicated by embedding similarity, and injected into the system prompt so the assistant can personalise tone and examples. Users must be able to view and delete what the assistant remembers, which builds trust and satisfies privacy expectations.

## Document memory

Uploaded files form a separate knowledge base searched with hybrid retrieval. Keeping document chunks in their own collection prevents conversational noise from polluting factual lookups and lets each collection use different thresholds.

## Privacy and control

Provide toggles to switch memory off, a button to forget everything, and automatic deletion of vector memories when a conversation is deleted. Do not store secrets such as passwords or API keys in memory. Memory writes should happen after the answer is displayed so that the user never waits for them.

## Evaluating memory

Test memory with scripted scenarios: state a fact in one chat, ask about it in a new chat, and check that the answer uses it. Also test negative cases, where the assistant must not reveal one user's information to another, and must not claim to remember something that was never said.
