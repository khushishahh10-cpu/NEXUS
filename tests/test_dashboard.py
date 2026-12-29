from app.dashboard import analyse, colored

GRAPH = 'digraph{rankdir=LR;\n"t1" [label="a"];\n"t2" [label="b"];\n"t1" -> "t2";}'

def ev(agent, message):
    return {"agent": agent, "message": message}

def test_states_retries_and_colors():
    events = [ev("graph", GRAPH), ev("supervisor", "Running t1"), ev("execute", "Attempt 1 failed for t1: x"),
              ev("execute", "t1 done: ok"), ev("supervisor", "Running t2")]
    out = analyse(events, "running")
    assert out["states"] == {"t1": "done", "t2": "running"} and out["retries"] == 1
    assert colored(GRAPH, out["states"]).endswith("}")
    assert analyse(events, "waiting_approval")["states"]["t2"] == "waiting"