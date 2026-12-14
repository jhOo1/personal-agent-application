"""Public recomputation for soft preference ablations."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from authority_results import ADVICE, baseline
from confirmation_results import require, TRACKS, passed
from support_results import load

LOCK = "7ce5300ded97a4f49beb89ba945233f5d0d6d08525d632c32fbdba6fae4f43d1"
ARMS = ("repeat", "one", "none", "count")


def report(data):
    require(data["version"] == LOCK and len(data["changes"]) == 42, "Intervention drift")
    tracks, _, old, _, _, positions = baseline()
    rp = {r["label"]: r for r in load("advice_retest")["rows"]}
    rows = data["changes"]
    cluster = {k[3:] for k in rows if k.startswith("rp_")}
    require(len(cluster) == 8 and len({rp[l]["question"] for l in cluster}) == 1, "Multiple prompts")
    counts = Counter()
    for l, r in rows.items():
        if l.startswith("rp_"):
            counts["advice"] += 1
        else:
            i, k = map(int, l.split("-"))
            require(f"{i:03d}-{k}" == l and k in range(len(old[i])), "Unknown position")
            counts[tracks[i]] += 1
        sizes = r["counts"]
        require(set(sizes) == set(r["scores"]) == set(ARMS), "Missing score")
        require(sizes["none"] == sizes["count"] and sum(sizes["repeat"]) > sum(sizes["one"])
                > sum(sizes["none"]), "Incorrect link counts")
        for n, o, t in zip(sizes["none"], sizes["one"], sizes["repeat"], strict=True):
            require(0 <= n <= o <= t, "Invalid edge filter")
        if r["matched"]:
            require(r["scores"]["none"] == r["scores"]["count"], "Identical input rescored")
    require([counts[t] for t in (*TRACKS, "advice")] == [10, 1, 23, 8], "Bad cohort")
    totals = {}
    for a in ARMS:
        pb = {i: list(v) for i, v in old.items()}
        advice = {k: v["scores"]["support"] for k, v in rp.items()}
        for label, row in rows.items():
            x = row["scores"][a]
            if label.startswith("rp_"):
                k = label[3:]
                require(set(x) == set(ADVICE) and all(type(v) is int for v in x.values())
                        and x["Micro"] in range(positions[k] + 1) and x["Macro"] in (0, 1)
                        and all(x[f] in range(6) for f in ADVICE[2:]), "Invalid grade")
                advice[k] = x
            else:
                i, k = map(int, label.split("-"))
                require(type(x) is int, "Missing score")
                pb[i][k] = x
        def fields(labels):
            return {k: sum(advice[l][k] for l in labels) for k in ADVICE}
        totals[a] = dict(persist=[sum(passed(t, pb[i]) for i in tracks if tracks[i] == t) for t in TRACKS],
                         advice=fields(rp), cluster=fields(cluster), retained=sum(
                             sum(r["counts"][a]) for l, r in rows.items() if l.startswith("rp_")))
    target, control = totals["none"], totals["repeat"]
    screen = (target["cluster"]["Micro"] > max(totals[a]["cluster"]["Micro"] for a in ("count", "repeat"))
              and target["cluster"]["Macro"] >= control["cluster"]["Macro"]
              and all(u >= v for u, v in zip(target["persist"], control["persist"], strict=True)))
    require("459-0" in rows and tracks[459] == TRACKS[-1], "Exhausted job missing")
    recovered = passed(tracks[459], [rows["459-0"]["scores"]["one"]])
    bu = [{a: passed(TRACKS[-1], [v]) for a, v in row["scores"].items()}
          for label, row in rows.items()
          if not label.startswith("rp_") and tracks[int(label.split("-")[0])] == TRACKS[-1]]
    changes = {}
    for arm in ("one", "none", "count"):
        wins = sum(r[arm] and not r["repeat"] for r in bu)
        losses = sum(r["repeat"] and not r[arm] for r in bu)
        require(wins - losses == totals[arm]["persist"][-1] - control["persist"][-1],
                "Changed BU comparison")
        changes[arm] = dict(wins=wins, losses=losses, passed_among_none_losses=sum(
            r["repeat"] and not r["none"] and r[arm] for r in bu))
    advice_shared = sum(rows["rp_" + k]["matched"] for k in cluster)
    return dict(results=totals, identical_inputs=sum(r["matched"] for r in rows.values()),
                shared_advice_inputs=advice_shared, beneficial_changes=changes,
                one_bu_before_recovery=totals["one"]["persist"][-1] - int(recovered),
                screen=screen)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed result")
    print(stats)
