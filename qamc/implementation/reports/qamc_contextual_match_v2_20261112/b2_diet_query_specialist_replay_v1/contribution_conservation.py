"""Trace accepted development proposals through the scheduled terminal writer."""
from collections import Counter
import json
import re

from deployment_cost import measure
from replay import ROOT, read
from serve_scheduled import generate
from serve_specialist import core
from task_dispatch import writer_wire


def main():
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    frames = read(ROOT/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    observations = {}
    terminal = {}

    def observe(task, sources, request):
        accepted = {}

        def capture(stage, wire):
            if stage == "Writer" and wire["messages"][0]["content"] != "You are a helpful assistant":
                packet = json.loads(wire["messages"][1]["content"])
                if accepted:
                    signature = json.dumps([task, sources], sort_keys=True)
                    observations[signature] = (packet, accepted.copy())
            receipt = request(stage, wire)
            if stage == "PacketPreparation":
                payload = json.loads(wire["messages"][1]["content"])
                state, _ = core.updated_state(task, sources, core.initial_state(payload["active"]), receipt)
                accepted.update({k:v for k,v in state.items() if v is not None})
            return receipt
        return generate(task, sources, capture)

    measure(generator=observe, terminal=terminal)
    counts = Counter()
    roles = Counter()
    case = {}
    closed_groups = set()
    closed_tasks = set()
    for uid, card in cards.items():
        if card["domain"] != "RPEval":
            continue
        counts["assignments"] += 1
        key = json.dumps([card["task"],card["sources"]], sort_keys=True)
        if key not in observations:
            continue
        packet, state = observations[key]
        counts["structured_with_accepted_proposal"] += 1
        before, _ = core.generalist_packet(card["task"], card["sources"], packet["task_expert"], state)
        reconstructed = json.loads(writer_wire(before)["messages"][1]["content"])
        assert reconstructed == packet
        for lane, proposal in state.items():
            value = core.compile_lane(card["task"],card["sources"],lane,json.dumps(proposal,ensure_ascii=False))
            if value != packet["uses"][lane]:
                counts["different_compiled_"+lane] += 1
                continue
            counts["identical_compiled_"+lane] += 1
        if "influence" not in state:
            continue
        ranks = core.rankings(core.public(card["task"],card["sources"]),state["influence"])
        positions = packet["uses"]["influence"]["positions"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",frames[uid]["frames"]["DetailedJudge"]["messages"][-1]["content"])
        assert len(labels) == len(card["sources"])
        for s,label in zip(card["sources"],labels):
            mid = s["memory_id"]
            rank = ranks[mid][0]
            if rank in "BC":
                counts["predicted_"+rank] += 1
                if positions.get(mid) != rank:
                    counts["without_matching_instruction_"+rank] += 1
                    reason = "count_mask" if mid in before["uses"]["influence"]["positions"] else "closed_gate"
                    counts[reason+"_"+rank+"_author_"+label] += 1
                    if reason == "closed_gate":
                        closed_groups.add(card["group"])
                        closed_tasks.add(uid)
                    roles[label] += 1
            if uid.endswith("implicit/041") and mid == "M0":
                case = dict(proposed=rank, written=positions.get(mid), expression=mid in packet["uses"].get("expression",{}))
    assert counts["assignments"] == 151 and case
    print(json.dumps(dict(counts=counts, closed_groups=len(closed_groups), closed_tasks=len(closed_tasks), missing_instruction_author_roles=roles, motivating_source=case), indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
