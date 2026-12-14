"""Ablate simultaneous soft influences within a decision, preserving constraints."""
import hashlib
import json


def competing(d):
    return len({e["source"] for e in d["evidence"] if e["kind"] == "preference"}) > 1


def rank(task, decision, edge):
    """Deterministic control, independent of scores, labels and preference type."""
    value = ["count-v1", task, decision["index"], decision["anchor"], edge["source"], edge["evidence"]]
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).digest()


def interventions(view):
    if not any(map(competing, view["decisions"])):
        return {}
    lists = {a: [] for a in ("repeat", "one", "none", "count")}
    for d in view["decisions"]:
        if not competing(d):
            for seq in lists.values():
                seq.append(d)
            continue
        edges = d["evidence"]
        mandatory = {i for i, e in enumerate(edges) if e["kind"] != "preference"}
        first = next(e["source"] for e in edges if e["kind"] == "preference")
        permutation = sorted(range(len(edges)), key=lambda i: rank(view["assignment"], d, edges[i]))
        masks = {"repeat": set(range(len(edges))), "none": mandatory,
                 "one": mandatory | {i for i, e in enumerate(edges) if e["source"] == first},
                 "count": set(permutation[:len(mandatory)])}
        for arm, seq in lists.items():
            seq.append(dict(d, evidence=[e for i, e in enumerate(edges) if i in masks[arm]]))
    return {a: dict(view, decisions=seq) for a, seq in lists.items()}
