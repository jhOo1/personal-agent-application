"""Remove inferred planning fields on nonempty KEEP packets; same-budget ordinary resample."""
import json
import sys
from pathlib import Path

from alternative_writer import run


def remove_plan(wire):
    message = wire["messages"][1]
    packet = json.loads(message["content"])
    if not packet["history"] or not packet.pop("task_expert"):
        raise ValueError("Expected a nonempty admitted packet and an inferred task plan")
    message["content"] = json.dumps(packet, ensure_ascii=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), intervention=remove_plan, experiment="admitted_plan_ablation_v1")
