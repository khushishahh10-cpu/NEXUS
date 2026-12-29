import pytest
from app import agents, graph, store, tools

GOOD = dict(name="math_tutor", role="Explains sums", responsibilities=["explain"],
            instructions="Explain each step simply.", tools=["calculate"])

@pytest.fixture
def db(monkeypatch):
    rows = {}
    def sql(q, *a):
        if q.startswith("SELECT"):
            return [{"spec": v} for (s, _), v in rows.items() if s == a[0]]
        if q.startswith("INSERT"):
            rows.setdefault((a[0], a[1]), a[2])
        return 0
    monkeypatch.setattr(store, "sql", sql)
    monkeypatch.setattr(store, "log", lambda *a: None)
    monkeypatch.setenv("DYNAMIC_AGENTS", "true")
    return rows

def design(**changes):
    return lambda *a: agents.AgentSpec(**{**GOOD, **changes})

@pytest.mark.parametrize("bad", [{"tools": ["shell"]}, {"name": "Bad Name!"}, {"instructions": "x"}])
def test_invalid_spec_rejected(bad):
    with pytest.raises(ValueError):
        agents.AgentSpec(**{**GOOD, **bad})

def test_create_then_reuse(db):
    assert agents.get_or_create("s", "maths", design())[1] is False
    spec, reused = agents.get_or_create("s", "maths", design(tools=[]))
    assert reused and spec.tools == ["calculate"] and len(db) == 1

def test_conversation_limit(db, monkeypatch):
    monkeypatch.setattr(agents, "MAX_STORED", 1)
    agents.get_or_create("s", "maths", design())
    with pytest.raises(RuntimeError):
        agents.get_or_create("s", "law", design(name="law_helper"))

def state(specialist):
    step = dict(agent="execute", instruction="work out 6*7", risky=False, specialist=specialist)
    return dict(task_id="t", session="s", request="6*7", context="", results=[], index=0, plan=[step])

def test_created_agent_runs_with_its_tool(db, monkeypatch):
    def ask(prompt, schema=None):
        if schema is agents.AgentSpec:
            return design()()
        assert "math_tutor" in prompt
        return graph.Action(tool="calculate", input="6*7")
    monkeypatch.setattr(graph, "ask", ask)
    assert graph.run_execute(state("maths")) == "6*7 = 42"

def test_agent_without_tool_cannot_calculate(db, monkeypatch):
    monkeypatch.setattr(tools, "calculate", lambda e: pytest.fail("tool not granted"))
    monkeypatch.setattr(graph, "ask", lambda p, schema=None: design(tools=[])() if schema else "words")
    assert graph.run_execute(state("maths")) == "words"

def test_no_agent_when_not_needed(db, monkeypatch):
    monkeypatch.setattr(graph, "ask", lambda p, schema=None: graph.Action(tool="none", input="") if schema else "ok")
    assert graph.run_execute(state("")) == "ok" and not db