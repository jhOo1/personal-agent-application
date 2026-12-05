"""Recover actual terminal writer packets from the original development deployment."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from deployment_cost import ROOT, generate, measure, read, sha


def inventory(new_packets=None):
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    old = read(ROOT/"feasible_fallback_writer_v1/private/SETTLED.json")["writers"]
    used = {cards[uid]["group"] for uid in old}
    packets, terminal = {}, {}
    def capture(task, sources, request):
        def record(stage, wire):
            if stage == "Writer":
                packets[sha(wire)] = wire
            return request(stage,wire)
        return generate(task,sources,record)
    measure(generator=capture, terminal=terminal)
    by = defaultdict(Counter)
    groups = defaultdict(set)
    old_wires = {}
    for p in (ROOT/"feasible_fallback_writer_v1/Writer/visible").glob("*/record.json"):
        u = read(p)["unit"]
        if u["method"] == "GENERAL":
            old_wires[u["root_id"]] = read(p.with_name("request.json"))["messages"][1:]
    assert len(old_wires) == len(old) == 58
    for uid,c in cards.items():
        if c["domain"] != "RPEval":
            continue
        cohort = "original" if uid in old else "same_group_new_task" if c["group"] in used else "new_group"
        tag,digest = terminal[uid]
        assert tag == "Writer" and digest in packets
        wire = packets[digest]
        body = wire["messages"][1]["content"]
        if uid in old:
            by[cohort]["original_user_packet_exact"] += wire["messages"][1:] == old_wires[uid]
        if body.lstrip().startswith("{"):
            packet = json.loads(body)
            assert "uses" in packet and "history" in packet
            ids = {x["memory_id"] for x in packet["history"]}
            roles = {v for k,v in packet["uses"].get("influence",{}).get("positions",{}).items() if k in ids}
            route = "compact_" + ("both" if {"B","C"} <= roles else "C" if "C" in roles else "B" if "B" in roles else "neither")
        else:
            items = json.loads(body.split("<Personas>\n")[1].split("\n<Question>")[0])
            route = "native_full" if items else "native_empty"
        if new_packets is not None and cohort == "new_group" and route.startswith("compact_"):
            new_packets[uid] = wire
        by[cohort][route] += 1
        groups[cohort].add(c["group"])
    return dict(cohorts=by, groups={k:len(v) for k,v in groups.items()})


if __name__ == "__main__":
    print(json.dumps(inventory(),indent=2,sort_keys=True))
