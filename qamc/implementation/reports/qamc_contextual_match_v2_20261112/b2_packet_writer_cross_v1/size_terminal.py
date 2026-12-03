"""Apply compact delivery to the calibrated set of visible-source counts."""
import json
from compact_terminal import HERE, build_writer, generate


def generate_size(task, sources, request):
    sizes = set(json.loads((HERE / "PACKET_SIZE_RULE.json").read_text())["compact_sizes"])
    system = generate.PROMPTS["writer"] + (HERE / "compact_suffix.txt").read_text()
    def call(stage, wire):
        if stage == "Writer":
            candidate = build_writer(wire, system)
            if candidate != wire:
                packet = json.loads(wire["messages"][1]["content"])
                if len(packet["history"]) in sizes:
                    wire = candidate
        return request(stage, wire)
    return generate.generate(task, sources, call)
