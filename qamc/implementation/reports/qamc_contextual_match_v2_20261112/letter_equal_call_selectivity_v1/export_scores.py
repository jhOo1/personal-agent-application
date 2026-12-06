"""Export unordered, numeric groups for verifying the equal-call deployment comparison."""
from collections import defaultdict
import json
from pathlib import Path
import sys
from attribute_scope import category
from summarize_run import HERE, load_panel, metrics, read


def encode(row):
    if metrics(row) is None:
        return None
    score = row["score"]
    return {"completeness": score["task_completeness"],
            "decisions": sorted([category(d["preference"]), int(d["appropriate"]), int(d["label"]=="follow")]
                                for d in score["decisions"])}


def export(repo):
    _, compiled, revised, gate, external = load_panel(repo)
    original = read(repo/"runs"/HERE.parent.name/"selectivity_withdrawal_v1/private/SETTLED.json")["rows"]
    profiles = {r["uid"]: r["group"] for r in original}
    groups = defaultdict(list)
    for uid, group in profiles.items():
        groups[group].append([encode(compiled.get(uid,gate[uid])),encode(revised.get(uid,external[uid]))])
    return sorted((sorted(rows,key=json.dumps) for rows in groups.values()),key=json.dumps)


if __name__ == "__main__":
    print(json.dumps(export(Path(sys.argv[1])),separators=(",",":")))
