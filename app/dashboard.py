"""Turns real log events into task states. Standard library only."""
import re

COLORS = {"pending": "#cbd5e1", "running": "#fde047", "waiting": "#fb923c", "done": "#86efac",
          "failed": "#fca5a5", "skipped": "#e9d5ff", "rejected": "#fca5a5"}

def analyse(events, status):
    graph, states, retries, errors = "", {}, 0, []
    for e in events:
        agent, msg = e["agent"], e["message"]
        if agent == "graph":
            graph, states = msg, {i: "pending" for i in re.findall(r'^"([^"]+)" \[label', msg, re.M)}
        elif agent == "supervisor" and msg.startswith("Running "):
            states.update({i: "running" for i in msg[8:].split(", ") if i in states})
        elif agent == "supervisor" and msg.startswith("Retrying"):
            retries += 1
            states.update({i: "pending" for i in re.split(r", |\s", msg) if i in states})
        elif msg.startswith("Attempt "):
            retries += 1
            errors.append(msg)
        elif m := re.match(r"(\S+) (done|failed|skipped|rejected): ", msg):
            if m[1] in states:
                states[m[1]] = m[2]
            if m[2] == "failed":
                errors.append(msg)
    if status in ("waiting_approval", "failed", "done", "cancelled"):
        end = {"waiting_approval": "waiting", "failed": "failed", "done": "done", "cancelled": "skipped"}[status]
        states = {i: end if s == "running" else s for i, s in states.items()}
    return {"graph": graph, "states": states, "retries": retries, "errors": errors}

def colored(graph, states):
    fills = "".join(f'\n"{i}" [style=filled fontcolor=black fillcolor="{COLORS[s]}"];' for i, s in states.items())
    style = 'digraph{bgcolor="transparent"; node [color="#808080"]; edge [color="#808080"];'
    return graph.rstrip()[:-1].replace("digraph{", style, 1) + fills + "\n}"

AGENTS = {"memory": "🧠 Memory", "planning": "🗺️ Planner", "supervisor": "🎯 Supervisor",
          "research": "🔎 Research", "execute": "⚙️ Executor", "escalation": "🙋 Human approval",
          "verification": "✅ Verifier"}

def active(events, status, states):
    """Agents working now, inferred from the order of real log events."""
    if status == "waiting_approval":
        return {"escalation"}
    if status != "running":
        return set()
    if not events:
        return {"memory"}
    last = events[-1]["agent"]
    if last == "memory":
        return {"planning"}
    running = [i for i, s in states.items() if s == "running"]
    if running:
        kinds = dict(re.findall(r'^"([^"]+)" \[label="\S+ (\w+)', next(
            (e["message"] for e in reversed(events) if e["agent"] == "graph"), ""), re.M))
        return {{"notify": "escalation"}.get(kinds.get(i), kinds.get(i, "execute")) for i in running}
    if states and all(s != "pending" for s in states.values()) and last != "verification":
        return {"verification"}
    return {"supervisor"}