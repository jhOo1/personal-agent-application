"""Evaluate a frozen single-source support branch from recorded serving decisions."""
import json
from collections import Counter
from pathlib import Path


def admit_single_support(action, ranks):
    return action == "NATIVE_EMPTY" and len(ranks) == 1 and next(iter(ranks.values()))[0] == "B"


def evaluate(run_root, labels=None):
    from qamc.common import parse_object
    from serve_specialist import core

    prev = run_root / "single_development_frozen_system_v2"
    new = run_root / "single_writer_exposure_v1"
    load = lambda p: json.loads(p.read_bytes())
    results = load(prev / "private/ANSWERS.json")
    frozen_scores = {(uid, arm): v for uid, arm, v in load(prev / "private/SETTLED.json")["scores"]}
    trial = load(new / "private/SETTLED.json")
    scores = {(u, a): v for u, a, v in trial["grades"]}
    decisions = {}
    for file in prev.glob("Wave*/visible/*/record.json"):
        rec = load(file)
        if rec["unit"]["method"] != "IPE" or rec["status"] != "OK":
            continue
        uid = rec["unit"]["root_id"]
        value = parse_object(load(file.with_name("response.json"))["answer"])
        public = core.public(dict(query="", current_context="", facts=[]), [dict(memory_id="M0", text="")])
        decisions[uid] = core.rankings(public, value)
    tally = Counter()
    for uid, row in results.items():
        enabled = admit_single_support(row["action"], decisions.get(uid, {}))
        old = frozen_scores.get((uid, "QAMC"))
        observed = scores.get((uid, "KEEP")) if enabled else old
        key = (enabled, old, observed)
        tally[key if labels is None else (labels[uid], *key)] += 1
    return sorted([list(k) + [v] for k, v in tally.items()], key=str)


if __name__ == "__main__":
    import sys
    labels = None
    if len(sys.argv) == 3:
        labels = {r["uid"]: r["author_label"] for r in json.loads(Path(sys.argv[2]).read_bytes())}
    print(json.dumps(evaluate(Path(sys.argv[1]), labels)))
