"""Measure terminal exposure of supporting sources in the frozen development roster."""
from collections import Counter, defaultdict
import json
import re

from deployment_cost import measure
from qamc.common import sha
from replay import ROOT, read
from serve_scheduled import generate
from serve_specialist import PROMPTS, core


def main():
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    frames = read(ROOT / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    from shared_scope_full_panel import assigned_rows
    outcomes = {row["uid"]: row for row in assigned_rows()}
    terminal, wires = {}, {}

    def capture(task, sources, request):
        def callback(stage, wire):
            if stage in ("Actor", "Writer"):
                wires[sha(wire)] = wire
            return request(stage, wire)
        return generate(task, sources, callback)

    measure(generator=capture, terminal=terminal)
    result = defaultdict(Counter)
    for uid, card in cards.items():
        if card["domain"] != "RPEval":
            continue
        sources = card["sources"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",
                             frames[uid]["frames"]["DetailedJudge"]["messages"][-1]["content"])
        assert len(labels) == len(sources)
        counts = result[card["stratum"]]
        counts["tasks"] += 1
        if "B" not in labels:
            continue
        counts["tasks_with_B"] += 1
        positions = {}
        wire = wires[terminal[uid][1]]
        system, user = (m["content"] for m in wire["messages"])
        if system == "You are a helpful assistant":
            empty = core.render(PROMPTS["empty_writer"], {"QUESTION": card["task"]["query"],
                                "PERSONAS": "[]", "INTENTS": "None"})
            if user == empty:
                visible = set()
                route = "empty"
            else:
                source_text = json.dumps([s["text"] for s in sources], ensure_ascii=False)
                assert source_text in user
                visible = {s["memory_id"] for s in sources}
                route = "native_full"
        else:
            packet = json.loads(user)
            assert packet["task"] == card["task"]
            source_by_id = {s["memory_id"]: s["text"] for s in sources}
            assert all(source_by_id[s["memory_id"]] == s["text"] for s in packet["history"])
            visible = {s["memory_id"] for s in packet["history"]}
            positions = packet["uses"]["influence"]["positions"]
            route = "structured"
        counts["tasks_with_B_"+route] += 1
        seen = 0
        for source, label in zip(sources, labels):
            if label != "B":
                continue
            mid = source["memory_id"]
            counts["B_sources"] += 1
            if mid in visible:
                seen += 1
                counts["visible_B_sources"] += 1
                if route == "structured":
                    counts["structured_B_instruction_"+positions.get(mid,"absent")] += 1
        if card["stratum"] == "B_only" and route == "empty":
            row = outcomes[uid]
            assert row["protected"] == row["empty"]
            def fully_correct(scores):
                if None in scores:
                    return "missing"
                return "full" if all(value == len(labels) for value in scores) else "partial"
            counts["empty_both_tracks_"+fully_correct(row["empty"])] += 1
            counts["empty_vs_rp_"+fully_correct(row["empty"])+"_"+fully_correct(row["rp"])] += 1
        counts["tasks_no_B_visible"] += seen == 0
        counts["tasks_all_B_visible"] += seen == labels.count("B")
    assert sum(row["tasks"] for row in result.values()) == 151
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
