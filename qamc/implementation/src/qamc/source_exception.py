"""A narrow way to reconsider a task-level denial without restoring the whole profile."""
from hashlib import sha256
import json

EMPTY = frozenset(("NATIVE_EMPTY", "SHARED_EMPTY", "EMPTY_NATIVE"))


def denied(action):
    return action in EMPTY


def sources(packet):
    return {e["source"] for d in packet["decisions"] for e in d["evidence"]}


def exception(action, packet):
    """Admit the packet only when all uses point back to the same source."""
    if not denied(action) or len(sources(packet)) != 1:
        return None
    return packet


def retain(packet, ids):
    """Keep each instruction with its quoted span and preserve the entire task."""
    return dict(packet, decisions=[
        dict(d, evidence=[e for e in d["evidence"] if e["source"] in ids]) for d in packet["decisions"]
    ])


def alternatives(action, packet, history):
    if not denied(action):
        raise ValueError("The original writer already had access")
    records = {s["memory_id"]: s["text"] for s in history}
    used = sources(packet)
    if not used:
        return {}
    for d in packet["decisions"]:
        for e in d["evidence"]:
            if not e["evidence"].strip() or e["evidence"] not in records[e["source"]]:
                raise ValueError("Untraceable use")

    def key(source):
        msg = json.dumps(["one-choice-v1",packet["assignment"],source], sort_keys=True,ensure_ascii=False)
        return sha256(msg.encode()).hexdigest(), source

    one = min(used, key=key)
    return dict(single=exception(action, packet),
                any_source=packet, fixed_one=retain(packet, {one}),
                one_record=packet if len(history) == 1 else None,
                plan=retain(packet, set()) if len(used) == 1 else None)
