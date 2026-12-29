"""Workflow DAG: validation, cycle detection, priorities and parallel waves."""
import json, os
from graphlib import TopologicalSorter

MAX_TASKS = int(os.getenv("MAX_TASKS", "4"))
AGENTS = {"research", "execute", "notify"}

def arrange(steps):
    """Returns tasks in a safe run order, each with a wave number. Raises ValueError if invalid."""
    if not 1 <= len(steps) <= MAX_TASKS:
        raise ValueError(f"plan needs 1 to {MAX_TASKS} tasks")
    tasks = {}
    for i, step in enumerate(steps, 1):
        t = dict(step, id=step.get("id") or f"t{i}", depends_on=step.get("depends_on") or [])
        if t["id"] in tasks:
            raise ValueError(f"duplicate id {t['id']}")
        if t.get("agent") not in AGENTS or not t.get("instruction", "").strip():
            raise ValueError(f"task {t['id']} has no valid agent or instruction")
        tasks[t["id"]] = t
    for t in tasks.values():
        if set(t["depends_on"]) - set(tasks):
            raise ValueError(f"task {t['id']} depends on an unknown task")
    sorter = TopologicalSorter({i: t["depends_on"] for i, t in tasks.items()})
    sorter.prepare()  # raises CycleError (a ValueError) on circular dependencies
    ordered, wave = [], 1
    while sorter.is_active():
        ready = sorted(sorter.get_ready(), key=lambda i: (tasks[i].get("priority", 3), i))
        ordered += [dict(tasks[i], wave=wave) for i in ready]
        sorter.done(*ready)
        wave += 1
    return ordered

def to_dot(plan):
    lines = ["digraph{rankdir=LR;"]
    for t in plan:
        label = f"{t['id']} {t['agent']} (wave {t['wave']})\n{t['instruction'][:50]}"
        lines.append(f"{json.dumps(t['id'])} [label={json.dumps(label, ensure_ascii=False)}];")
        lines += [f"{json.dumps(d)} -> {json.dumps(t['id'])};" for d in t["depends_on"]]
    return "\n".join(lines) + "}"