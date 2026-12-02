"""Enumerate physical terminal requests attainable by the registered reader, without reading its estimates."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and not os.environ.get("QAMC_FINAL_PACKET_PROBE"):
    prior = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    script = prior.read_text().replace('script="$1/released_comparison.py"', 'script="$QAMC_FINAL_PACKET_PROBE"')
    os.environ["QAMC_FINAL_PACKET_PROBE"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", script, str(prior), *sys.argv[1:]])
sys.path[:0] = [str(HERE.parent / name) for name in ("b2_independent_admission_v1", "b2_empty_native_delivery_v1")]
from qamc.pa.core import Memory, PublicTask
from admission import eligible
from compose import compose_writer
from closure_comparators import offline
from count_gap import physical, ROOT, READ, sha
from empty_delivery import ARMS


def inventory():
    root = ROOT / "b2_direct_packet_v1"
    frozen = READ(root / "private/FROZEN.json")
    done = READ(root / "private/SETTLED.json")
    assert sha(frozen) == done["freeze"] == "0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e"
    paths = physical(root, done, "PacketWriter")
    origins = {(u, arm): (paths[v, a], h) for u, arm, v, a, h in done["physical_origins"]["PacketWriter"]}
    counts = defaultdict(Counter)
    wires = defaultdict(lambda: defaultdict(set))
    for uid, card in frozen["cards"].items():
        packet = done["traces"][uid]["GENERAL_ONE"]["writer_packet"]
        current = packet["task"]
        path, digest = origins[uid, "GENERAL_ONE"]
        wire = READ(path.with_name("request.json"))
        assert digest == sha(wire)
        task = PublicTask(uid, current["query"], tuple(Memory(**m) for m in card["sources"]),
                          current["current_context"], tuple(current["facts"]))
        d = card["domain"]
        counts[d]["assigned"] += 1
        original = {}
        for writer in ARMS:
            _, chosen, request = compose_writer(task, wire, packet, None, check_admission=False, empty_writer=writer)
            original[writer] = (chosen, request)
            if chosen == writer:
                wires[d, writer]["original_empty"].add(sha(request))
        old_empty = original[ARMS[0]][0] == ARMS[0]
        counts[d]["original_empty"] += int(old_empty)
        if not eligible(packet):
            for writer in ARMS:
                action, chosen, request = compose_writer(task, wire, packet, None, check_admission=True, empty_writer=writer)
                assert action == "KEEP" and (chosen, request) == original[writer]
            continue
        assert not old_empty
        counts[d]["admission_applicable"] += 1
        for order, expected_action in (("CBA", "KEEP"), ("ABC", "CLOSE")):
            rank = {"rankings": [{"memory_id": m.memory_id, "order": order} for m in task.memories]}
            for writer in ARMS:
                action, chosen, request = compose_writer(task, wire, packet, rank, check_admission=True, empty_writer=writer)
                assert action == expected_action
                if action == "KEEP":
                    assert request == wire and chosen == "GENERAL_ONE"
                elif chosen == writer:
                    wires[d, writer]["after_close"].add(sha(request))
                if writer == ARMS[0] and expected_action == "CLOSE":
                    counts[d]["newly_empty_if_closed"] += int(chosen == writer)
    return {
        "counts": dict(counts),
        "possible_unique_wires": {d: {arm: {
            "original_empty": len(wires[d,arm]["original_empty"]),
            "after_close": len(wires[d,arm]["after_close"]),
            "already_in_original_empty": len(wires[d,arm]["after_close"] & wires[d,arm]["original_empty"]),
            "additional": len(wires[d,arm]["after_close"] - wires[d,arm]["original_empty"]),
        } for arm in ARMS} for d in sorted(counts)},
    }


if __name__ == "__main__":
    sys.addaudithook(offline)
    print(json.dumps(inventory(), ensure_ascii=False, sort_keys=True, indent=2))
