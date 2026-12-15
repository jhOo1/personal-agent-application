"""Verify writer-request reuse and score both matched and actual-change panels."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import TRACKS, require, passed
from support_results import load
import personal_results as prior

LOCK = "ffb892aa84d2150c1c09ed32d6e2ed0dda012ecfe313f8ae3a86f3fda49afc85"
SAME = "276e23860dfe93f13af52dbe65cfd9d6727ae42c975a654c7c0ed353d06590de"
ARMS = ("repeat", "linked", "single", "corroborate", "complete", "combined")


def apply(data):
    old = prior.validate(load("personal"))
    tracks, groups, prior_scores, _ = prior.persist(old)
    rows = data["rows"]
    dig = {k: r["origins"] for k, r in rows.items()}
    key = sha256(json.dumps(dig, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    require(data["version"] == LOCK and key == SAME and len(rows) == 134, "Assignment changed")
    selected = {k for k in old if old[k]["added"]["linked"] and not k.startswith("rp_")}
    require(set(rows) == selected and sum(len(r["fresh"]) for r in rows.values()) == 36,
            "Changed study set")
    panel = {a:{i:list(s) for i, s in prior_scores["previous"].items()} for a in
             ("previous", *ARMS, *(a + "_only" for a in ARMS[2:]))}
    for name, r in rows.items():
        i, pos = map(int, name.split("-"))
        origin = r["origins"]
        extra = r["fresh"]
        require(set(origin) == set(ARMS) and set(extra) == set(origin.values()) - {"repeat", "linked"},
                "Unexpected generation")
        merged = {**old[name]["scores"], **extra}
        for a in ARMS:
            value = merged[origin[a]]
            require(type(value) == int, "Missing rating")
            panel[a][i][pos] = value
            if a in ARMS[2:] and origin[a] != "repeat":
                panel[a + "_only"][i][pos] = value
    require(panel["linked"] == prior_scores["linked_only"], "Earlier linked grades changed")
    return tracks, groups, panel


def report(data):
    tracks, _, panel = apply(data)
    hits = {a: {i for i, seq in records.items() if passed(tracks[i], seq)} for a, records in panel.items()}
    summary = {}
    for name, good in hits.items():
        n = [sum(tracks[i] == t for i in good) for t in TRACKS]
        row = summary[name] = dict(passes=n, mean=round((n[0]+n[1]+2*n[2])/6, 4))
        control = "previous" if name.endswith("_only") or name == "previous" else "repeat"
        row.update(gained=sorted(good-hits[control]), lost=sorted(hits[control]-good))
    def advances(a, b):
        return all(x >= y + (i == 2) for i, (x, y) in enumerate(
            zip(summary[a]["passes"], summary[b]["passes"], strict=True)))
    active = {a: [sum(r["origins"][a] != "repeat" and tracks[int(k.split("-")[0])] == t
                       for k, r in data["rows"].items()) for t in TRACKS] for a in ARMS[2:]}
    return dict(tracks=TRACKS, active=active, scores=summary,
                advance=advances("combined", "repeat") and advances("combined_only", "previous"))


if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path, nargs="?", default=HERE / "corroboration.json")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(json.loads(json.dumps(result)) == load("corroboration_stats"), "Totals changed")
    print(result["scores"], result["advance"])
