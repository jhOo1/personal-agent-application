"""Check the paired advice and persistence comparison with the fixed integrated roster."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require, TRACKS, passed
from support_results import load
import unified_grading_results as advice
from unified_results import recovery

LOCK = "cc8e48b9506803d02deb402e2ad7b60a205a3bff738e5272b58b5e3dda2a64dd"
ROSTER = "121ee9270631f4cd399c6ee28276e83a3b50972c290900026adb221082fca3a9"
PROPOSE = ("neutral", "personal")
ARMS = ("repeat", "withdraw", *PROPOSE)


def validate(data):
    rows = data["rows"]
    roster = {k: [v["dropped"], v["foci"]] for k, v in rows.items()}
    key = sha256(json.dumps(roster, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    require(data["version"] == LOCK and key == ROSTER, "Different inputs or policy")
    for v in rows.values():
        scores = v["scores"]
        require(set(scores) == set(ARMS) and set(v["valid"]) == set(PROPOSE) and
                all(type(x) is bool for x in [v["matched"], *v["valid"].values()]), "Unpaired inputs")
        for arm in PROPOSE:
            if not v["valid"][arm]:
                require(scores[arm] == scores["withdraw"], "Broken fallback")
        if v["matched"]:
            require(scores["neutral"] == scores["personal"], "Rescored an identical proposal")
    return rows


def report(data):
    rows = validate(data)
    records, _, _ = advice.recover()
    affected = {k[3:] for k in rows if k.startswith("rp_")}
    rp = {r["label"]: r for r in records if r["label"] in affected}
    require(len(rp) == 6 and len({r["question"] for r in rp.values()}) == 1 and
            all(r["wave"] == "advice_retest" for r in rp.values()), "Wrong advice question")
    tracks, _, scores, *_ = recovery.strict.reconstruct(recovery.rebuild(load("referent_recovery")))
    touched = [(int(k.split("-")[0]), int(k.split("-")[1]), r)
               for k, r in rows.items() if not k.startswith("rp_")]
    require(Counter(tracks[i] for i, _, _ in touched) == {TRACKS[0]: 10, TRACKS[-1]: 21},
            "Wrong history draws")
    outcomes, bu = {}, {}
    for a in ARMS:
        ratings = {i: list(r) for i, r in scores["resolve"].items()}
        for i, k, item in touched:
            s = item["scores"][a]
            require(type(s) is int, "Unsettled case")
            ratings[i][k] = s
        passes = {i: passed(tracks[i], x) for i, x in ratings.items()}
        bu[a] = {i: passes[i] for i, _, _ in touched if tracks[i] == TRACKS[-1]}
        subset = {k: rows["rp_" + k]["scores"][a] for k in rp}
        for k, score in subset.items():
            advice.validate(dict.fromkeys(advice.ARMS, score), rp[k]["positions"])
        outcomes[a] = dict(persist=[sum(passes[i] for i in tracks if tracks[i] == t) for t in TRACKS],
                           advice={f: sum(s[f] for s in subset.values()) for f in advice.FIELDS},
                           affected_bu=sum(bu[a].values()))
    moves = {}
    for a in ARMS[:-1]:
        d = Counter(int(x) - int(bu[a][i]) for i, x in bu["personal"].items())
        moves[a] = dict(wins=d[1], losses=d[-1], net=d[1] - d[-1])
    # Post hoc diagnostic. Keep both fallback and parsed outcomes in the primary analysis.
    parsed = {i for i, _, r in touched if tracks[i] == TRACKS[-1] and all(r["valid"].values())}
    transitions = Counter(int(bu["personal"][i]) - int(bu["neutral"][i]) for i in parsed)
    valid_bu = dict(n=len(parsed), wins=transitions[1], losses=transitions[-1],
                    hits={a: sum(bu[a][i] for i in parsed) for a in ARMS})
    trial, current = outcomes["personal"], outcomes["repeat"]
    screen = (all(moves[k]["net"] > 0 for k in ("neutral", "withdraw")) and
              all(x >= y for x, y in zip(trial["persist"], current["persist"], strict=True)) and
              trial["advice"]["Micro"] > current["advice"]["Micro"] and
              trial["advice"]["Macro"] >= current["advice"]["Macro"])
    return dict(outcomes=outcomes, bu_changes=moves, screen=screen, valid_bu=valid_bu,
                positions=sum(r["positions"] for r in rp.values()),
                matched=sum(r["matched"] for r in rows.values()),
                valid={a: sum(r["valid"][a] for r in rows.values()) for a in PROPOSE})


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--check", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.check:
        require(result == json.loads(args.check.read_bytes()), "Changed summary")
    if args.save:
        args.save.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result)
