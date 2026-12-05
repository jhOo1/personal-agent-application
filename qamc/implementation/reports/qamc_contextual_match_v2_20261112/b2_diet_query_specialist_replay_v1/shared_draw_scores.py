"""Compare actual shared task-only texts to their reconstructed RP opponents on matched histories."""
from collections import Counter, defaultdict
import json
from pathlib import Path

from batch_draw_identity import audit, HERE, read
from shared_scope_full_panel import assigned_rows


def outcome(row, arm):
    scores = row["scores"][arm]
    if any(n is not None and n < row["positions"] for n in scores):
        return "fail"
    return "unknown" if None in scores else "pass"


def joint(sides):
    return "fail" if "fail" in sides else "unknown" if "unknown" in sides else "pass"


def aligned_inputs(empty_matches=None):
    pairs = []
    audit(pairs, empty_matches)
    assigned = sorted(assigned_rows(),key=lambda r:(r["family"],r["inputs"],r["stratum"]))
    grades = read(HERE/"QWEN_WRITER_CORRECTION.json")["rows"]
    indexed = {}
    for source, row in zip(assigned,grades,strict=True):
        assert (source["family"],source["inputs"],source["stratum"]) == (row["task"],row["task_history"],row["stratum"])
        assert source["empty"] == row["scores"]["empty"] and source["rp"] == row["scores"]["rp"]
        indexed[source["uid"]] = row
    return pairs, indexed


def run():
    pairs, indexed = aligned_inputs()
    states = defaultdict(Counter)
    unique = set()
    for a,b in pairs:
        left,right = indexed[a],indexed[b]
        assert left["task"] == right["task"] and left["stratum"] == "all_A"
        own = [outcome(r,"empty") for r in (left,right)]
        rp = [outcome(r,"rp") for r in (left,right)]
        states["shared_ignore/applicable"]["/".join(own)] += 1
        states["joint_shared/rp"][joint(own)+"/"+joint(rp)] += 1
        states["joint_shared/role_oracle"][joint(own)+"/"+joint([own[0],rp[1]])] += 1
        unique.add(b)
    for uid in unique:
        row = indexed[uid]
        states["distinct_applicable_shared/rp"][outcome(row,"empty")+"/"+outcome(row,"rp")] += 1
    return dict(pairs=len(pairs), distinct_inputs=len({u for pair in pairs for u in pair}),
                groups=len({indexed[a]["group"] for a,_ in pairs}), qwen=states)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
