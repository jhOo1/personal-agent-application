"""Verify demand-first retrieval with matched assignment, budget and delivery controls."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import TRACKS, require, passed
from support_results import load
import personal_results as prior

LOCK = "7f227b448e32448764a7efc899e41c53ae8fd32aabe11f452154ae3efb395259"
READS = ("generic", "specific")
# Use the prior accounting functions for identical experimental designs.
NAMES = dict(direct="generic", linked="specific", repeat="repeat", previous="previous",
             direct_only="generic_only", linked_only="specific_only")


def accounting(data, *, expected=LOCK):
    old = prior.validate(load("personal"))
    require(data["version"] == expected and set(old) == set(data["rows"]), "Changed inquiry cohort")
    rows = {}
    for k, r in data["rows"].items():
        n = r["questions"]
        require(n is None or type(n) is int and 0 <= n <= 4, "Invalid question count")
        require(r["closed"] == old[k]["closed"] and type(r["closed"]) is bool
                and type(r["same"]) is bool, "Changed gate")
        require(set(r) == {"questions","closed","same","added","unproposed","valid","scores"}
                and all(set(r[f]) == set(READS) for f in ("added","unproposed","valid")),
                "Unknown fields")
        active = any(r["added"].values())
        require(set(r["scores"]) == ({"repeat", *READS} if active else set()), "Unmatched grade")
        for a in READS:
            valid, count, new = r["valid"][a], r["added"][a], r["unproposed"][a]
            require(type(valid) is bool and type(count) is int and type(new) is int and
                    0 <= new <= count <= 4 and (n or not valid) and (valid or count == 0),
                    "Added a source without a valid question and answer")
            require(not active or count or r["scores"][a] == r["scores"]["repeat"], "Changed fallback")
        if r["same"]:
            require(all(r[f]["specific"] == r[f]["generic"] for f in ("added","unproposed"))
                    and (not active or r["scores"]["specific"] == r["scores"]["generic"]),
                    "Identical writer inputs disagree")
        else:
            require(active, "Inactive difference")
        row = rows[k] = dict(closed=r["closed"], same=r["same"])
        for f in ("added","unproposed","valid","scores"):
            row[f] = {a: r[f][alias] for a,alias in NAMES.items() if alias in r[f]}
    return rows


def report(data, intervals=True, *, expected=LOCK):
    rows = accounting(data,expected=expected)
    tracks, groups, panel, labels = prior.persist(rows)
    rp = {NAMES[a]: stats for a,stats in prior.advise(rows).items()}
    hits = {NAMES[a]: {i:int(passed(tracks[i], v)) for i,v in scores.items()}
            for a, scores in panel.items()}
    summary = {}
    for a, result in hits.items():
        total = [sum(result[i] for i in tracks if tracks[i] == t) for t in TRACKS]
        summary[a] = dict(passes=total, mean=round((total[0]+total[1]+2*total[2])/6, 4))
    seen = {int(k.split("-")[0]):"regenerated" for k, row in rows.items()
            if not k.startswith("rp_") and row["scores"]}
    paired = {}
    for a,b in (("specific","repeat"),("specific","generic"),("specific_only","previous")):
        result = prior.comparisons.contrasts(tracks, groups, hits, seen, a, b, intervals)
        result["gained"] = sorted(i for i in tracks if hits[a][i] > hits[b][i])
        result["lost"] = sorted(i for i in tracks if hits[a][i] < hits[b][i])
        paired[b] = result

    def dominates(a, b):
        return (all(x >= y + (i == 2) for i,(x,y) in enumerate(
                    zip(summary[a]["passes"], summary[b]["passes"], strict=True)))
                and all(rp[a][k] >= rp[b][k] for k in ("Macro","Micro"))
                and all(rp[a][k] <= rp[b][k] for k in ("UPB","Judge")))

    advance = (dominates("specific","repeat") and dominates("specific_only","previous")
               and summary["specific"]["mean"] > summary["generic"]["mean"])
    counts = {}
    for t in (*TRACKS, "advice"):
        subset = [row for k,row in data["rows"].items() if labels[k] == t]
        counts[t] = dict(questions=dict(Counter(str(r["questions"]) for r in subset)),
                         regenerated=sum(bool(r["scores"]) for r in subset),
                         different=sum(not r["same"] for r in subset))
        for a in READS:
            counts[t][a] = dict(changed=sum(bool(r["added"][a]) for r in subset),
                                 invalid=sum(bool(r["questions"]) and not r["valid"][a] for r in subset),
                                 reopened=sum(bool(r["added"][a]) and r["closed"] for r in subset))
    return dict(counts=counts, scores=summary, advice=rp, specific_vs=paired, advance=advance)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path, nargs="?", default=HERE / "inquiry.json")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(json.loads(json.dumps(result)) == load("inquiry_stats"), "Changed statistics")
    print(result["scores"], result["advance"])
