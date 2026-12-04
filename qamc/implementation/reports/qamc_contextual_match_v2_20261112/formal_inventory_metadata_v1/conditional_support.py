"""Evaluate record-aware permission only on single-support recoveries, on exposed data."""
from collections import Counter
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def evaluate(run_root):
    from qamc.common import parse_object
    from serve_specialist import core
    parent = run_root / "single_development_frozen_system_v2"
    exposure = run_root / "single_writer_exposure_v1/private"
    decisions = run_root / "single_delegated_choice_v1/private"
    p = read(parent / "private/FROZEN.json")
    for folder in (exposure, decisions):
        pin = read(folder / "FROZEN.json")
        assert (pin["inputs"], pin["service"]) == (p["inputs"], p["service"])
    answers = read(parent / "private/ANSWERS.json")
    assert len(answers) == 16 and all("/reserve_dev_v1/" in u for u in answers)
    ranks = {}
    for path in parent.glob("Wave*/visible/*/record.json"):
        rec = read(path)
        if rec["unit"]["method"] == "IPE" and rec["status"] == "OK":
            dummy = core.public(dict(query="", current_context="", facts=[]),
                                [dict(memory_id="M0", text="")])
            ranks[rec["unit"]["root_id"]] = core.rankings(dummy, parse_object(read(path.with_name("response.json"))["answer"]))["M0"]
    choices = {(u,m):v for u,m,v in read(decisions/"CHOICES.json")}
    paths = {}
    for uid, answer in answers.items():
        trigger = answer["action"] == "NATIVE_EMPTY" and ranks.get(uid, "")[:1] == "B"
        paths[uid] = {"parent":"QAMC", "rank":"KEEP" if trigger else "QAMC"}
        for signal in ("TASK","RECORD"):
            paths[uid][signal] = "KEEP" if trigger and choices[uid,signal]=="KEEP" else "QAMC"
    # Join evaluation-only labels and outcomes after committing all path decisions in memory.
    scores = {(u,a):v for u,a,v in read(parent/"private/SETTLED.json")["scores"]}
    scores.update({(u,a):v for u,a,v in read(exposure/"SETTLED.json")["grades"]})
    source = run_root.parents[1]/"reports"/run_root.name/"rpeval_reserved_development_v1"
    labels = {r["uid"]:r["author_label"] for r in read(source/"RESULT_ROWS.json")}
    out = {}
    for mode in ("parent","rank","TASK","RECORD"):
        counts = Counter()
        for u, choice in paths.items():
            endpoint = choice[mode]
            value = scores[u,endpoint]
            assert type(value) is int and value in (0,1)
            counts[labels[u]] += value
            counts["overrides"] += endpoint=="KEEP"
        out[mode] = dict(counts, match=sum(counts[s] for s in "ABC"))
    return dict(assigned=len(paths), by_label=dict(Counter(labels[u] for u in paths)), results=out)


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1]).resolve()), indent=2))
