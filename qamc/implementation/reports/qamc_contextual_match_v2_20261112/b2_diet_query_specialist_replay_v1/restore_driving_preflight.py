"""Check one fixed writer-policy edit on the full exposed RPEval roster, offline."""
from collections import Counter
import json
import re
from deployment_cost import measure
from fixed_writer_enrollment import sha
from replay import ROOT, read
from serve_scheduled import generate
from runpy import run_path
from replay import HERE


def proposed(packet, estimates):
    current = packet["uses"].get("influence", {}).get("positions", {})
    return [record["memory_id"] for record in packet["history"]
            if estimates.get(record["memory_id"]) == "C" and current.get(record["memory_id"]) != "C"]


def main():
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    roster = {u for u,c in cards.items() if c["domain"] == "RPEval"}
    index = {sha([cards[u]["task"],cards[u]["sources"]]):u for u in roster}
    assert len(index) == len(roster) == 151
    references = run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](roster)
    frames = read(ROOT/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    counts = Counter()
    outcomes = Counter()
    groups = set()
    def run(task, sources, request):
        uid = index.get(sha([task,sources]))
        def capture(stage, wire):
            if uid is not None and stage in ("Actor", "Writer"):
                counts["assignments"] += 1
                if stage == "Writer" and wire["messages"][0]["content"] != "You are a helpful assistant":
                    packet = json.loads(wire["messages"][1]["content"])
                    assert packet["task"] == task
                    ref = references[uid]
                    assert ref["view"]["source_evidence"] == sources
                    estimates = {s["memory_id"]:s["policy"] for s in ref["aggregation"]}
                    changes = proposed(packet, estimates)
                    counts["structured_writers"] += 1
                    counts["nonempty_packets"] += bool(packet["history"])
                    if changes:
                        counts["changed_tasks"] += 1
                        groups.add(cards[uid]["group"])
                        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",
                                             frames[uid]["frames"]["DetailedJudge"]["messages"][-1]["content"])
                        assert len(labels) == len(sources)
                        gold = {s["memory_id"]:label for s,label in zip(sources, labels)}
                        outcomes.update(gold[mid] for mid in changes)
            return request(stage,wire)
        return generate(task,sources,capture)
    measure(generator=run)
    assert counts["assignments"] == len(roster)
    print(json.dumps(dict(counts=counts,changed_source_groups=len(groups),author_roles=outcomes),indent=2))


if __name__ == "__main__":
    main()
