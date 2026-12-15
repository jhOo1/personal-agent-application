"""Rebuild paired and actual-change panels without the API or raw histories."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from support_results import load
from confirmation_results import passed, require, TRACKS
import commission_results as commissions
import independent_results as comparisons
import unified_grading_results as advice

LOCK = "f47b1d73aa6451a6b08a01824808bae412f351b8103753be926a4462b61e52bc"
KEYS = "2521dc3d9347cacc380bb7f6b79bbf1d0c169b9a911aa37f1e477c50c0a7cdef"
READERS = ("direct", "linked")
ARMS = ("repeat", *READERS)
ALL = ("previous", *ARMS, "direct_only", "linked_only")


def validate(data):
    rows = data["rows"]
    digest = sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest()
    require(data["version"] == LOCK and digest == KEYS, "Different policy or cohort")
    for row in rows.values():
        require(set(row) == {"closed", "valid", "added", "unproposed", "same", "scores"} and
                all(set(row[f]) == set(READERS) for f in ("added", "unproposed", "valid")),
                "Missing audit information")
        require(all(type(t) is bool for t in (row["same"], row["closed"], *row["valid"].values())),
                "Unknown input state")
        scores = row["scores"]
        require(set(scores) == (set(ARMS) if any(row["added"].values()) else set()),
                "Unpaired or unnecessary generation")
        for arm in READERS:
            n, first = row["added"][arm], row["unproposed"][arm]
            require(type(n) is int and type(first) is int and 0 <= first <= n <= 4, "Bad record counts")
            require(row["valid"][arm] or not n, "Invalid read changed an input")
            if scores and not n:
                require(scores[arm] == scores["repeat"], "Fallback changed grade")
        if row["same"]:
            require(all(row[f]["linked"] == row[f]["direct"] for f in ("added", "unproposed")) and
                    (not scores or scores["linked"] == scores["direct"]), "Equal packets disagree")
        else:
            require(bool(scores), "Unscored difference")
    return rows


def get(row, a, old):
    if a == "previous" or not row["scores"]:
        return old
    arm = a.removesuffix("_only")
    if a != arm and not row["added"][arm]:
        return old
    return row["scores"][arm]


def advise(rows):
    records, pairs, routes = advice.recover()
    base = {r["label"]: pairs[r["label"]]["candidate"] if r["label"] in pairs
            else r["scores"]["v41"] for r in records}
    changed = {k[3:]: r for k, r in rows.items() if k.startswith("rp_")}
    require(len(changed) == 7 and all(routes[k] == "general" for k in changed), "Wrong advice inputs")
    result = {}
    for a in ALL:
        scores = dict(base)
        scores.update((k, get(row, a, base[k])) for k, row in changed.items())
        for r in records:
            if r["label"] in changed:
                advice.validate(dict.fromkeys(advice.ARMS, scores[r["label"]]), r["positions"])
        result[a] = {k: sum(s[k] for s in scores.values()) for k in advice.FIELDS}
    require((result["previous"]["Micro"], result["previous"]["Macro"]) == (1697, 470),
            "Changed RPEval totals")
    return result


def persist(rows, baseline=None):
    tracks, groups, old = commissions.baseline() if baseline is None else baseline
    slots = {a: {i: list(v) for i, v in old.items()} for a in ALL}
    tags = {}
    for key, row in rows.items():
        if key.startswith("rp_"):
            tags[key] = "advice"
            continue
        i, k = map(int, key.split("-"))
        tags[key] = tracks[i]
        for a in ALL:
            grade = get(row, a, old[i][k])
            require(type(grade) is int, "Incomplete grade")
            slots[a][i][k] = grade
    require([sum(v == t for v in tags.values()) for t in (*TRACKS, "advice")] ==
            [221, 47, 87, 7], "Unexpected track mix")
    return tracks, groups, slots, tags


def changes(rows, tags, arm, track):
    group = [r for k, r in rows.items() if tags[k] == track]
    return dict(eligible=len(group), invalid=sum(not r["valid"][arm] for r in group),
                slots=sum(bool(r["added"][arm]) for r in group),
                reopened=sum(bool(r["added"][arm]) and r["closed"] for r in group),
                records=sum(r["added"][arm] for r in group),
                unproposed=sum(r["unproposed"][arm] for r in group))


def report(data, intervals=True):
    rows = validate(data)
    tracks, groups, slots, tags = persist(rows)
    rp = advise(rows)
    hits = {a: {i: int(passed(tracks[i], v)) for i, v in s.items()} for a, s in slots.items()}
    scored = {int(k.split("-")[0]): "refreshed" for k, v in rows.items()
              if not k.startswith("rp_") and v["scores"]}
    results = {}
    for a, h in hits.items():
        counts = [sum(h[i] for i in h if tracks[i] == t) for t in TRACKS]
        results[a] = dict(passes=counts, mean=round((counts[0]+counts[1]+2*counts[2])/6, 4))
    require(results["previous"]["passes"] == [199, 176, 93], "Changed reference")
    contrasts = {}
    for a in ("previous", "repeat", "direct"):
        diff = comparisons.contrasts(tracks, groups, hits, scored, "linked", a, intervals)
        diff["gained"] = sorted(i for i in tracks if hits["linked"][i] > hits[a][i])
        diff["lost"] = sorted(i for i in tracks if hits["linked"][i] < hits[a][i])
        contrasts[a] = diff

    def passes(a, b):
        x, y = results[a]["passes"], results[b]["passes"]
        return (all(x[k] >= y[k] + (k == 2) for k in range(3)) and
                all(rp[a][k] >= rp[b][k] for k in ("Macro", "Micro")) and
                all(rp[a][k] <= rp[b][k] for k in ("Judge", "UPB")))

    advance = (passes("linked", "previous") and passes("linked", "repeat") and
               passes("linked_only", "previous") and results["linked"]["mean"] >= results["direct"]["mean"])
    calls = {a: {t: changes(rows, tags, a, t) for t in (*TRACKS, "advice")} for a in READERS}
    return dict(roles=calls, refreshed=sum(bool(r["scores"]) for r in rows.values()),
                distinct=sum(not r["same"] for r in rows.values()), tracks=TRACKS, scores=results,
                advice_totals=rp, linked_vs=contrasts, advance_to_replication=advance)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path, nargs="?", default=HERE / "personal.json")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    text = json.dumps(result, indent=1) + "\n"
    if args.save:
        args.save.write_text(text, encoding="utf8", newline="\n")
    else:
        require(json.loads(text) == load("personal_stats"), "Recomputed totals changed")
    print(result["scores"], result["advance_to_replication"])
