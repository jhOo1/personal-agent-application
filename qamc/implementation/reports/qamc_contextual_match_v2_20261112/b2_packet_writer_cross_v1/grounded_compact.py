"""Use compact delivery only when every exposed source has a grounding assignment."""
import json
from compact_terminal import HERE, build_writer, generate


def select_writer(wire, compact_system):
    candidate = build_writer(wire, compact_system)
    if candidate == wire:
        return wire
    packet = json.loads(wire["messages"][1]["content"])
    visible = {source["memory_id"] for source in packet["history"]}
    grounded = set(packet["uses"].get("grounding", []))
    return candidate if visible and visible <= grounded else wire


def generate_grounded(task, sources, request):
    system = generate.PROMPTS["writer"] + (HERE / "compact_suffix.txt").read_text()
    def call(stage, wire):
        return request(stage, select_writer(wire, system) if stage == "Writer" else wire)
    return generate.generate(task, sources, call)
