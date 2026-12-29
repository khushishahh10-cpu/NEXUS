import pytest
from app import planner

def task(i, deps=(), priority=3):
    return dict(id=i, agent="execute", instruction="do " + i, depends_on=list(deps), priority=priority)

def test_dependencies_waves_and_priority():
    plan = planner.arrange([task("c", ["a", "b"]), task("a", priority=2), task("b", priority=1)])
    assert [(t["id"], t["wave"]) for t in plan] == [("b", 1), ("a", 1), ("c", 2)]

@pytest.mark.parametrize("bad", [
    [task("a", ["b"]), task("b", ["a"])], [task("a", ["a"])], [task("a", ["x"])],
    [task("a"), task("a")], [], [task(str(i)) for i in range(9)]])
def test_invalid_plans_rejected(bad):
    with pytest.raises(ValueError):
        planner.arrange(bad)

def test_dependent_of_failed_task_is_skipped(monkeypatch):
    pytest.importorskip("langgraph")
    from app import graph, store
    monkeypatch.setattr(store, "log", lambda *a: None)
    s = dict(task_id="t", index=0, blocked=["t1"], plan=[task("t2", ["t1"])])
    out = graph.attempt(s, "execute", lambda _: pytest.fail("must not run"))
    assert out["outcomes"]["t2"]["status"] == "skipped"