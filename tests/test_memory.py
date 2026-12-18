from services import chat_store
from services.memory import looks_personal, parse_fact_list


def test_fact_gate_and_parser():
    assert looks_personal("I'm studying for GATE") and looks_personal("my favourite language is Python")
    assert not looks_personal("What is the capital of France?")
    assert parse_fact_list('Sure! ["The user likes Python.", "ok"]') == ["The user likes Python."]
    assert parse_fact_list("not json") == [] and parse_fact_list("[1, 2]") == []


def test_learn_dedupe_isolate_delete(svc, make_user):
    a, b = make_user("alice"), make_user("bob")
    assert svc.facts.learn_from(a, "s1", "I'm studying for the GATE exam") == ["The user is studying for the GATE exam."]
    assert svc.facts.learn_from(a, "s1", "I'm studying for the GATE exam") == []        # duplicate
    assert svc.facts.learn_from(a, "s1", "What is RAG?") == []                           # no personal cue
    assert svc.facts.list_facts(b) == []                                                 # isolation
    fid = svc.facts.list_facts(a)[0]["id"]
    assert svc.facts.delete_fact(b, fid) is False
    assert svc.facts.delete_fact(a, fid) is True and svc.store.facts.count() == 0


def test_conversation_memory_cross_session_recall_and_cleanup(svc, make_user):
    u = make_user("alice")
    svc.memory.save_exchange(u, "old-chat", "my dog is called Bruno", "Nice name for a dog called Bruno!")
    svc.memory.save_exchange(u, "other", "what is docker compose", "Compose defines multi-container apps")
    hits = svc.memory.recall(u, "new-chat", "what is my dog called Bruno")
    assert hits and "Bruno" in hits[0]["text"] and hits[0]["same_session"] is False

    # already visible in the short-term window -> not recalled again
    assert svc.memory.recall(u, "new-chat", "what is my dog called Bruno",
                             recent_texts=["my dog is called Bruno"]) == []

    svc.memory.delete_session(u, "old-chat")
    assert not any("Bruno" in h["text"] for h in svc.memory.recall(u, "new-chat", "dog Bruno"))


def test_memory_is_isolated_between_users(svc, make_user):
    a, b = make_user("alice"), make_user("bob")
    svc.memory.save_exchange(a, "s", "my passport number is 123", "noted")
    assert svc.memory.recall(b, "s2", "passport number") == []


def test_relevant_facts_all_when_few(svc, make_user):
    u = make_user("alice")
    svc.facts.add_facts(u, ["The user likes Python.", "The user lives in Lucknow."])
    assert len(svc.facts.relevant_facts(u, "anything at all")) == 2


def test_chat_store_ordering_ownership_and_limit(make_user):
    a, b = make_user("alice"), make_user("bob")
    sid = chat_store.create_chat_session(a)
    for i in range(3):
        chat_store.save_exchange(a, sid, f"q{i}", f"a{i}")
    history = chat_store.get_chat_history(a, sid)
    assert [m["content"] for m in history] == ["q0", "a0", "q1", "a1", "q2", "a2"]
    assert [m["content"] for m in chat_store.get_chat_history(a, sid, limit=4)] == ["q1", "a1", "q2", "a2"]
    assert chat_store.get_chat_history(b, sid) == []                    # not owner
    assert chat_store.delete_chat(b, sid) is False and chat_store.delete_chat(a, sid) is True
