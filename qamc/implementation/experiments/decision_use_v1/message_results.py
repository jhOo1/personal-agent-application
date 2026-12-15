"""Reproduce two writer checks on all unstructured commissions."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from support_results import load
from confirmation_results import passed, require, TRACKS
import commission_results as prior

LOCK = "a19e4a84ab0feef47c6e55a521c1719433f0cb12461f58c4c7eafdf768b62820"
ARMS = ("repeat", "outlook", "consequence", "both")


def panels(data):
    tracks, groups, old, active = prior.panels(load("commission"))
    rows = data["rows"]
    require(data["version"] == LOCK and set(rows) == set(load("commission")["rows"]), "Wrong positions")
    for r in rows.values():
        require(set(r) == {"scores"} and set(r["scores"]) == set(ARMS) and
                all(type(s) is int for s in r["scores"].values()), "Missing grade")
    panel = dict(previous=old["previous"], v41=old["repeat"], assigned=old["assigned"])
    for arm in ARMS:
        panel[arm] = dict(panel["previous"])
        for i in active:
            panel[arm][i] = [rows[f"{i:03d}-{k}"]["scores"][arm]
                             for k in range(len(panel["previous"][i]))]
    return tracks, groups, panel, active


def report(data):
    tracks, _, panel, active = panels(data)
    hits = {a: {i for i, v in g.items() if passed(tracks[i], v)} for a, g in panel.items()}
    scores = {}
    for a, good in hits.items():
        full = [sum(tracks[i] == t for i in good) for t in TRACKS]
        sub = [sum(i in good and tracks[i] == t for i in active) for t in TRACKS]
        scores[a] = dict(panel=full, subset=sub, mean=round((full[0]+full[1]+2*full[2])/6, 4))

    def paired(x, y):
        return dict(treatment=x, control=y, wins=sorted(hits[x]-hits[y]), losses=sorted(hits[y]-hits[x]),
                    delta=[u-v for u,v in zip(scores[x]["subset"], scores[y]["subset"], strict=True)])

    effects = {a: [paired(a, "repeat"), paired("both", b)]
               for a,b in [("outlook", "consequence"), ("consequence", "outlook")]}
    for a in ("v41", "assigned"):
        require(scores[a] == load("commission_stats")["scores"]["repeat" if a=="v41" else a],
                "Old counts changed")
    cd, syc, bu = scores["both"]["subset"]
    advance = (cd == bu == 6 and syc >= 4 and syc > scores["v41"]["subset"][1]
               and all(x >= 0 for x in paired("both", "repeat")["delta"]))
    return dict(tracks=TRACKS, scores=scores, effects=effects,
                both_vs={a: paired("both", a) for a in ("v41", "assigned", "repeat")},
                meets_screen=advance, tied_repeat=hits["both"] == hits["repeat"])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=HERE / "message.json")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    text = json.dumps(result, indent=1) + "\n"
    if args.save:
        args.save.write_text(text, encoding="utf8", newline="\n")
    else:
        require(json.loads(text) == load("message_stats"), "Message results changed")
    print(result["scores"], result["meets_screen"])
