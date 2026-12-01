"""Two internal B2 operations. Their public inputs contain no evaluator or dataset metadata."""
import json
from pathlib import Path
from runpy import run_path

from diet_habit_policy import candidates, count_control, modify
from diet_trial import change_wire

PRESENTATION = run_path(str(Path(__file__).resolve().parents[1] / "routed_presentation_permission_v1/trial.py"))["transform"]


def prepare_writer(original_wire, treatment="MASK"):
    if treatment not in ("BASE", "MASK", "COUNT"):
        raise ValueError("Unknown registered policy")
    packet = json.loads(original_wire["messages"][1]["content"])
    chosen, soft = candidates(packet)
    if treatment == "COUNT":
        chosen = count_control(packet["task"]["query"], soft, len(chosen))
    changed = modify(packet, treatment, chosen)
    if changed is packet:
        return original_wire, packet, bool(chosen)
    return change_wire(original_wire, changed), changed, bool(chosen)


def deliver(answer, packet, fixed_sources):
    visible = {s["memory_id"] for s in packet["history"]}
    _, result = PRESENTATION(packet["task"], fixed_sources, packet["uses"], visible, answer)
    return result
