"""Source- and task-separated development search over archived planning and writing programs."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

from audit_admitted_plan import directly_parsed_scores, read, records

ARMS = (
    ("ordinary", "admitted_alternative_writer_v1", "ordinary"),
    ("repeat", "admitted_plan_ablation_v1", "ordinary"),
    ("scope", "admitted_alternative_writer_v1", "scoped"),
    ("no_plan", "admitted_plan_ablation_v1", "scoped"),
    ("task_plan", "admitted_evidence_planner_v1", "ordinary"),
    ("evidence_plan", "admitted_evidence_planner_v1", "scoped"),
)
TRACKS = ("DetailedJudge", "Figure14Judge")


def features(packet):
    roles = packet["uses"].get("influence", {}).get("positions", {})
    ids = {s["memory_id"] for s in packet["history"]}
    return (sum(v == "C" for v in roles.values()) >= 2,
            "B" in roles.values(), bool(ids - roles.keys()),
            bool(packet["uses"].get("expression")))


def fit(train, allowed, dynamic):
    rules = [(0, a, a) for a in allowed]
    if dynamic:
        rules.extend((i, a, b) for i, a, b in product(range(4), allowed, allowed) if a != b)
    def value(rule):
        chosen = [r["scores"][select(rule, r)] for r in train]
        sums = [sum(s[t]-r["scores"]["ordinary"][t] for s,r in zip(chosen,train)) for t in range(2)]
        return min(sums), sum(sums), rule[1] == rule[2]
    return max(rules, key=value)


def select(rule, row):
    i, on, off = rule
    return on if row["features"][i] else off


def replay(root):
    cards = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    roster = {}
    for p, rec in records(root/ARMS[0][1], "Writer"):
        uid = rec["unit"]["root_id"]
        if rec["unit"]["method"] != "ordinary":
            continue
        packet = json.loads(read(p.with_name("request.json"))["messages"][1]["content"])
        c = cards[uid]
        assert c["partition"] == "development" and c["task"] == packet["task"]
        roster[uid] = dict(wire=read(p.with_name("request.json")), service=rec["reference_config_sha256"], scores={}, features=features(packet), task=c["task"], group=c["group"], n=len(c["sources"]))
    assert len(roster) == len({r["group"] for r in roster.values()}) == 25
    for name, folder, arm in ARMS:
        checked = set()
        for p, rec in records(root/folder, "Writer"):
            if rec["unit"]["method"] != arm:
                continue
            u = rec["unit"]["root_id"]
            assert u not in checked and rec["reference_config_sha256"] == roster[u]["service"]
            checked.add(u)
            if name == "repeat":
                assert read(p.with_name("request.json")) == roster[u]["wire"]
        assert checked == roster.keys()
        scores = [directly_parsed_scores(root/folder, track) for track in TRACKS]
        for u,r in roster.items():
            pair = [s.get((u,arm)) for s in scores]
            if all(p is not None and p[1] == r["n"] for p in pair):
                r["scores"][name] = [p[0] for p in pair]
    rows = [r for r in roster.values() if len(r["scores"]) == len(ARMS)]
    def sums(picks):
        return [sum(row["scores"][arm][t] for row,arm in zip(rows,picks,strict=True)) for t in range(2)]
    out = dict(assigned=len(roster), common=len(rows), positions=sum(r["n"] for r in rows),
               fixed={a:sums([a]*len(rows)) for a,_,_ in ARMS})
    eligible = ("ordinary","scope","no_plan","task_plan","evidence_plan")
    for label, arms, dynamic in (("fold_static",eligible,False),("fold_dynamic",eligible,True),
                                 ("repeat_placebo",("ordinary","repeat"),True)):
        picks = []
        for row in rows:
            train = [r for r in rows if r["group"] != row["group"] and r["task"] != row["task"]]
            assert train
            picks.append(select(fit(train, arms, dynamic),row))
        out[label] = dict(scores=sums(picks), choices=Counter(picks))
    allwins = Counter()
    for row in rows:
        for arm in ("evidence_plan","task_plan","scope","no_plan","repeat"):
            if all(row["scores"][arm][t] > max(row["scores"][a][t] for a in
                       (("ordinary","repeat") if arm != "repeat" else ("ordinary",))) for t in range(2)):
                allwins[arm] += 1
    out["strict_wins_both_tracks_over_two_ordinary_draws_except_repeat_vs_first"] = allwins
    out["union_strict_wins_over_two_draws"] = sum(any(
        all(r["scores"][arm][t] > max(r["scores"]["ordinary"][t],r["scores"]["repeat"][t]) for t in range(2))
        for arm in eligible if arm != "ordinary") for r in rows)
    return out


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2,sort_keys=True))
