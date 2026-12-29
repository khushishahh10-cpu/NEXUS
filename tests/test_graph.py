from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from app import graph, store, tools

def fake_ask(prompt, schema=None):
    if schema is graph.Plan:
        return graph.Plan(steps=[graph.Step(agent="notify", instruction="hi")])
    if schema is graph.Verdict:
        return graph.Verdict(passed=True, feedback="ok")
    if schema is graph.Fact:
        return graph.Fact(fact="")
    return "done"

def test_notify_waits_for_approval(monkeypatch):
    sent = []
    monkeypatch.setattr(graph, "ask", fake_ask)
    monkeypatch.setattr(tools, "send_webhook", lambda t: sent.append(t) or "Sent")
    for name in ("log", "recall", "history"):
        monkeypatch.setattr(store, name, lambda *a: "")
    g, cfg = graph.build(MemorySaver()), {"configurable": {"thread_id": "t"}}
    out = g.invoke({"task_id": "t", "session": "s", "request": "send hi"}, cfg)
    assert "__interrupt__" in out and sent == []
    assert g.invoke(Command(resume=True), cfg)["answer"] == "done"
    assert sent == ["hi"]

def test_calculator():
    assert tools.calculate("2+3*4") == 14
