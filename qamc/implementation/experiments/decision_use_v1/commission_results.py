"""Rebuild the complete panel and its controls from anonymized ratings only."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import passed, require, TRACKS
from support_results import load
import referent_recovery_results as recovery

LOCK = "87e83b0fefb351a98c5815445f514765c0ac84ad5e1ed09183f6a5a597c9f463"
KEYS = "d2c2b19c1c014d3c6f0fa5b81acec60fde807e9a432d3a54dfeefc6ef8bb2522"
ARMS = ("repeat", "blank", "open", "assigned")


def baseline():
    t, g, panel, *_ = recovery.strict.reconstruct(recovery.rebuild(load("referent_recovery")))
    return t, g, panel["resolve"]


def roster(data):
    require(data["version"] == LOCK, "Mismatched generation policy")
    rows = data["rows"]
    digest = sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest()
    require(digest == KEYS, "Mismatched positions")
    for r in rows.values():
        e, same, s = r["edges"], r["same"], r["scores"]
        require(set(s) == set(ARMS) and all(type(x) is int for x in s.values()), "Partial grades")
        require(set(e) == set(ARMS[1:]) and all(type(x) is int and x >= 0 for x in e.values())
                and e["blank"] == 0, "Unexpected evidence")
        require(set(same) == {"open", "blank"} and same["blank"] == (e["assigned"] == 0),
                "Bad control")
        for a, equal in same.items():
            require(type(equal) is bool and (not equal or (s[a] == s["assigned"] and
                    e[a] == e["assigned"])), "Matched request changed grade or evidence")
    return rows


def panels(data):
    rows = roster(data)
    tracks, groups, old = baseline()
    active = sorted({int(k.split("-")[0]) for k in rows})
    require(len({groups[i] for i in active}) == len(active), "Linked requests within subset")
    require([sum(tracks[i] == t for i in active) for t in TRACKS] == [6, 5, 6], "Scope changed")
    panel = dict(previous=old)
    for a in ARMS:
        panel[a] = dict(old)
        for i in active:
            panel[a][i] = [rows[f"{i:03d}-{k}"]["scores"][a] for k in range(len(old[i]))]
    return tracks, groups, panel, active


def evaluate(data):
    tracks, _, panel, active = panels(data)
    require(len(tracks) == 500 and [sum(t == u for u in tracks.values()) for t in TRACKS]
            == [200, 200, 100], "Panel changed")
    passed_ids = {a: {i for i, v in ratings.items() if passed(tracks[i], v)}
                  for a, ratings in panel.items()}
    summary = {}
    for a, good in passed_ids.items():
        subset = [sum(i in good and tracks[i] == t for i in active) for t in TRACKS]
        counts = [sum(tracks[i] == t for i in good) for t in TRACKS]
        summary[a] = dict(subset=subset, panel=counts,
                          mean=round((counts[0] + counts[1] + 2 * counts[2]) / 6, 4))
    require(summary["previous"]["panel"] == [199, 176, 93] and
            summary["previous"]["subset"] == [5, 0, 5], "Baseline changed")
    assigned = passed_ids["assigned"]
    contrasts = {}
    for a, good in passed_ids.items():
        if a == "assigned":
            continue
        differences = {}
        for t in TRACKS:
            keys = {i for i in active if tracks[i] == t}
            differences[t] = dict(gained=sorted((assigned - good) & keys),
                                  lost=sorted((good - assigned) & keys))
        contrasts[a] = differences
    now = summary["assigned"]
    replicate = all(now["subset"][k] >= summary[a]["subset"][k] + (k == 1)
                    for k in range(3) for a in ("previous", "repeat"))
    replicate &= all(now["mean"] >= summary[a]["mean"] for a in ("open", "blank"))
    same = {t: {a: sum(r["same"][a] for k, r in data["rows"].items()
                       if tracks[int(k.split("-")[0])] == t) for a in ("blank", "open")} for t in TRACKS}
    return dict(tracks=TRACKS, scores=summary, paired=contrasts, identical=same,
                advance_to_replication=replicate)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=HERE / "commission.json")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    report = evaluate(json.loads(args.ledger.read_bytes()))
    text = json.dumps(report, indent=1) + "\n"
    if args.save:
        args.save.write_text(text, encoding="utf8", newline="\n")
    else:
        require(json.loads(text) == load("commission_stats"), "Derived counts changed")
    print(report["scores"], report["advance_to_replication"])
