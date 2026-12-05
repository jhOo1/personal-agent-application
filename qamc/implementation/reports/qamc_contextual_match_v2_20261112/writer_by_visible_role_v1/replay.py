"""Replay two deterministic pre-generation policies on the same user packets."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from qamc.common import sha


def read(path):
    return json.loads(path.read_bytes())


def choose(packet, priority):
    exposed = {s["memory_id"] for s in packet["history"]}
    influence = packet["uses"].get("influence", {})
    roles = {v for k, v in influence.get("positions", {}).items() if k in exposed}
    contracts = {"B": "CONSTRUCT", "C": "FEASIBLE"}
    return next((contracts[k] for k in priority if k in roles), "GENERAL")


def replay(root):
    methods = {"GENERAL": "feasible_fallback_writer_v1", "FEASIBLE": "feasible_fallback_writer_v1",
               "CONSTRUCT": "self_contained_option_writer_v1"}
    tracks = ("DetailedJudge", "Figure14Judge")
    wires = defaultdict(dict)
    grades = {}
    for study in sorted(set(methods.values())):
        grades[study] = read(root/study/"private/SETTLED.json")["grades"]
        for path in (root/study/"Writer/visible").glob("*/record.json"):
            rec = read(path)
            uid, method = (rec["unit"][k] for k in ("root_id","method"))
            wire = read(path.with_name("request.json"))
            assert method in methods and method not in wires[uid] and sha(wire) == rec["request_sha256"]
            wires[uid][method] = wire
    assert len(wires) == 58
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    totals = defaultdict(Counter)
    group_diff = defaultdict(lambda: defaultdict(Counter))
    selected = defaultdict(Counter)
    keep = read(root/"qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")["grades"]
    comparable = defaultdict(Counter)
    n = positions = 0
    for uid, requests in wires.items():
        assert set(requests) == set(methods)
        reference = requests["GENERAL"]
        for w in requests.values():
            assert {k:v for k,v in w.items() if k != "messages"} == {k:v for k,v in reference.items() if k != "messages"}
            assert w["messages"][1:] == reference["messages"][1:]
        packet = json.loads(reference["messages"][1]["content"])
        routes = {m:m for m in methods}
        for priority in ("CB","BC"):
            routes[priority] = choose(packet, priority)
            selected[priority][routes[priority]] += 1
        scores = {(t,m):grades[s][t].get(uid, {}).get(m, {}) for m,s in methods.items() for t in tracks}
        if any(g.get("status") != "OK" for g in scores.values()):
            continue
        old = {t:keep[t].get(uid, {}).get("KEEP", {}) for t in tracks}
        if all(g.get("status") == "OK" for g in old.values()):
            for row in (comparable["all"], comparable[cards[uid]["stratum"]]):
                row["tasks"] += 1
                row["positions"] += len(cards[uid]["sources"])
                for t in tracks:
                    for policy in ("KEEP", "GENERAL", "CB", "BC"):
                        grade = old[t] if policy == "KEEP" else scores[t,routes[policy]]
                        row[t+"/"+policy] += grade.get("match",grade)["matched"]
        scores = {k: g.get("match", g) for k, g in scores.items()}
        n += 1
        den, = {g["positions"] for g in scores.values()}
        positions += den
        for t in tracks:
            for policy, m in routes.items():
                v = scores[t,m]["matched"]
                totals[t][policy] += v
                group_diff[t][policy][cards[uid]["group"]] += v - scores[t,"GENERAL"]["matched"]
    loo = {t:{m:[sum(ds.values())-max(ds.values()),sum(ds.values())-min(ds.values())] for m,ds in groups.items()} for t,groups in group_diff.items()}
    return dict(keep_common=comparable, allocated=len(wires), common=n, positions=positions, common_groups=len(group_diff[tracks[0]]["GENERAL"]), selected=selected, totals=totals, omit_group_vs_general=loo)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2,sort_keys=True))
