"""Trace frozen terminal requests on all fixed-task history pairs before comparing scores."""
from collections import Counter, defaultdict
import json

from anchor_history_pairs import exact
from deployment_cost import measure
from replay import HERE, ROOT, read
from serve_correspondence import generate
from serve_specialist import PROMPTS, core, uses_specialist
from shared_scope_full_panel import assigned_rows, joint_bounds


def main():
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    by_task = {}
    def capture(task, sources, request):
        def inspect(stage, wire):
            if stage == "Writer":
                empty = core.text_request("You are a helpful assistant", core.render(PROMPTS["empty_writer"],
                    {"QUESTION": task["query"], "PERSONAS": "[]", "INTENTS": "None"}), cap=4096)
                if wire == empty:
                    kind = "native_empty"
                elif wire["messages"][0] == empty["messages"][0]:
                    assert all(wire[k]==empty[k] for k in wire if k!="messages")
                    if uses_specialist(task):
                        assert json.dumps([s["text"] for s in sources],ensure_ascii=False) in wire["messages"][1]["content"]
                    kind = "native_other"
                else:
                    packet = json.loads(wire["messages"][1]["content"])
                    kind = "packet_with_history" if packet["history"] else "packet_empty"
                by_task[json.dumps([task,sources],sort_keys=True)] = kind
            return request(stage, wire)
        return generate(task,sources,inspect)
    measure(generator=capture)
    rows = assigned_rows()
    for r in rows:
        c = cards[r["uid"]]
        r["kind"] = by_task[json.dumps([c["task"],c["sources"]],sort_keys=True)]
        r["dispatch"] = r["protected"] if c["sources"] and uses_specialist(c["task"]) else r["grounded"]
    groups = defaultdict(Counter)
    gain_tasks = defaultdict(set)
    passes = defaultdict(Counter)
    for a in rows:
        if a["stratum"] != "all_A":
            continue
        for b in rows:
            if b["stratum"] == "all_A" or a["family"] != b["family"] or a["inputs"] == b["inputs"]:
                continue
            ca, cb = (cards[r["uid"]] for r in (a,b))
            assert ca["task"] == cb["task"] and ca["sources"] != cb["sources"]
            bounds = [joint_bounds((a,b), arm) for arm in ("dispatch","empty")]
            assert all(lo==hi for lo,hi in bounds)
            (x,_),(y,_) = bounds
            label = "gain" if x>y else "loss" if y>x else "tie"
            key = (b["stratum"], a["kind"], b["kind"])
            groups[key][label] += 1
            passes[key].update(candidate=x, empty=y)
            if label=="gain":
                assert exact(b,"empty")==0 and exact(a,"empty")==1
                gain_tasks[key].add(b["uid"])
    assert sum(sum(v.values()) for v in groups.values())==114
    print(json.dumps([dict(stratum=s,ignore_writer=i,applicable_writer=b,counts=v,passes=passes[(s,i,b)],
                           distinct_gain_tasks=len(gain_tasks[(s,i,b)]))
                      for (s,i,b),v in sorted(groups.items())],indent=2))

if __name__ == "__main__":
    main()
