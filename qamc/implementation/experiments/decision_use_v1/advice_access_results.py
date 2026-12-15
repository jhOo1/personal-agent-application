"""Reconstruct all RPEval presentations for each frozen post-draft policy."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import unified_grading_results as source
from confirmation_results import require, DRAWS, SEED
from support_results import load

LOCK = "6fbf348ac70729d924f5d42a74a93b53cb91ddddda7da2eeb3fa4df70c4196ad"
ARMS = ("draft", "editor", "specific")


def screen(routes):
    general = {k for k, t in routes.items() if t == "general"}
    visible = {k[3:] for k in load("assign_screen") if k.startswith("rp_")}
    require(visible < general and len(visible) == 24 and len(general) == 52, "New advice roster")
    return general - visible


def validate(row, before, positions):
    require(set(row) == {"path", "invalid", "authorized", "groups", "scores"} and
            row["path"] in ("keep", "check") and
            type(row["invalid"]) is bool and type(row["authorized"]) is bool,
            "Unknown decision")
    ids, scores = row["groups"], row["scores"]
    require(set(ids) == set(scores) == set(ARMS) and ids["draft"] == 0 and
            all(type(i) is int for i in ids.values()) and
            set(ids.values()) == set(range(len(set(ids.values())))), "Invalid text groups")
    require(scores["draft"] == before, "Wrong initial judgment")
    if row["invalid"] or row["path"] == "keep":
        require(not row["authorized"], "Invalid permission")
    if not row["authorized"]:
        require(max(ids.values()) == 0, "Unapproved revision")
    for a in ARMS:
        source.validate(dict(v41=before, candidate=scores[a]), positions)
        for c in ARMS:
            require(ids[a] != ids[c] or scores[a] == scores[c], "Identical answers disagree")


def panel(rows, pairs, edits, arm, against):
    out = []
    for r in rows:
        k = r["label"]
        old = r["scores"]["v41"]
        initial = pairs[k]["candidate"] if k in pairs else old
        final = edits[k]["scores"][arm] if k in edits else initial
        changed = k in pairs if against == "v41" else k in edits and edits[k]["groups"][arm] != 0
        out.append(dict(r, changed=changed, scores=dict(
            v41=old if against == "v41" else initial, one_record=final)))
    return out


def report(data):
    rows, pairs, routes = source.recover()
    require(data["version"] == LOCK and set(data["rows"]) == screen(routes), "Missing or extra advice")
    cases = data["rows"]
    positions = {r["label"]: r["positions"] for r in rows}
    require(len(rows) == len(positions) == 600, "Wrong number of presentations")
    for k, r in cases.items():
        validate(r, pairs[k]["candidate"], positions[k])
    archived = load("unified_stats")["advice"]["panels"]["retest"]["full"]
    before = source.prior.describe(panel(rows, pairs, cases, "draft", "v41"))
    require(all(archived[k] == v for k, v in before.items()), "Starting result differs")
    summaries = {}
    for arm in ARMS[1:]:
        series = panel(rows, pairs, cases, arm, "v41")
        delta = panel(rows, pairs, cases, arm, "draft")
        changed = sum(r["changed"] for r in delta)
        current = source.prior.describe(series)
        compare = source.prior.compare(series)
        extra = source.prior.compare(delta)
        if not changed:
            require(current == before and compare == archived["paired"], "Unchanged answers drifted")
        summaries[arm] = dict(changed=changed, totals=current["totals"]["one_record"],
                              means=current["means"]["one_record"], vs_frozen=compare, vs_draft=extra)
    return dict(n=len(rows), questions=before["questions"], positions=before["positions"],
                screened=len(cases), paths=dict(Counter(r["path"] for r in cases.values())),
                invalid=sum(r["invalid"] for r in cases.values()),
                authorized=sum(r["authorized"] for r in cases.values()),
                frozen=before["means"]["v41"], draft=before["means"]["one_record"],
                comparisons=summaries, seed=SEED, draws=DRAWS)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.check:
        require(result == json.loads(args.check.read_bytes()), "Summary mismatch")
    if args.save:
        args.save.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
    print(result["paths"], result["authorized"], result["invalid"])
    for tag, values in result["comparisons"].items():
        print(tag, values["changed"], values["means"], values["vs_frozen"]["Macro"])
