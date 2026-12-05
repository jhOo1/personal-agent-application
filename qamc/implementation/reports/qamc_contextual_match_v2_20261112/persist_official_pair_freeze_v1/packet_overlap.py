"""Count identical scorer payloads across pinned development packets without dispatch."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def compare(research):
    reports = Path(__file__).resolve().parent.parent
    runs = research / "runs" / reports.name
    parent = "persist_official_pair_freeze_v1"
    packets = (
        ("specialists49", parent, "FROZEN.json", "COUNTS.json", "packet_sha"),
        ("qamc34", parent, "QAMC_P_WIRES.json", "QAMC_P_COUNTS.json", "packet_sha256"),
        ("candidate9", "persist_release_three_judge_v1", "FROZEN_QAMC_NATIVE_9.json", "FROZEN_NATIVE_PACKET.json", "packet_sha256"),
        ("risk_bridge13", "persist_release_risk_epochs_v1", "NATIVE_13.json", "NATIVE_PACKET.json", "packet_sha256"),
    )
    keys, counts = {}, {}
    for name, folder, private, public, field in packets:
        packet = json.loads((runs / folder / "private" / private).read_bytes())
        assert digest(packet) == json.loads((reports / folder / public).read_bytes())[field]
        wires = packet["wires"] if "wires" in packet else packet["jobs"]
        assignments = [a[-1] for a in packet["assignments"]]
        assert set(wires) == {a for a in assignments if a is not None}
        for wire in wires.values():
            assert wire["model"] == "moonshotai/kimi-k2-thinking" and wire["temperature"] == 0
            assert wire["provider"] == {"order": ["google-vertex"], "allow_fallbacks": False}
            assert wire["reasoning"] == {"effort": "high", "enabled": True}
        keys[name] = {digest(wire) for wire in wires.values()}
        counts[name] = dict(allocated=len(assignments), missing=assignments.count(None),
                            stored_keys=len(wires), unique_payloads=len(keys[name]))
    return dict(packets=counts, intersections={f"{a} & {b}": len(keys[a] & keys[b])
                for a, b in combinations(keys, 2)}, union=len(set.union(*keys.values())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    print(json.dumps(compare(parser.parse_args().research), indent=2))
