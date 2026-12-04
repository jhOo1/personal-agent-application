"""Apply the already tested letter-writer substitution to the alternate exact packet."""
import argparse
import importlib.util
import json
from pathlib import Path

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("letter_cross", here.parent / "gate_packet_writer_transfer_v1/crossover.py")
cross = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cross)
source_run = cross.PRIVATE
cross.RUN = cross.ROOT / here.name
cross.PRIVATE = cross.RUN / "private"
cross.ARM = "EFFECT_PACKET_COMMON_WRITER"


def prepare():
    original = cross.READ(source_run / "FROZEN.json")
    cards = cross.READ(cross.BASE / "FROZEN.json")["cards"]
    archive = {(r["uid"], r["method"]): r for r in cross.READ(cross.SPECIALIST)}
    jobs = {}
    for uid, previous in original["cards"].items():
        card = cards[uid]
        assert card["partition"] == "development" and card["domain"] == "BenchPreS"
        gate = archive[uid, "GEPA_SELECTED_BOUNDS"]["actor_request"]
        effect = archive[uid, "GOAL_EFFECT_GEPA"]
        if effect["actor_status"] != "OK":
            continue
        wire = effect["actor_request"]
        assert cross.sha(wire) == effect["actor_request_sha256"]
        def parts(w):
            prefix, marker, tail = w["messages"][0]["content"].rpartition("<memories>")
            assert prefix and marker and tail.rstrip().endswith("</memories>")
            return prefix, marker + tail
        gate_prefix, block = parts(gate)
        concise_prefix, old_block = parts(previous["request"])
        effect_prefix, effect_block = parts(wire)
        assert block == old_block and gate_prefix == effect_prefix
        request = cross.CROSS["with_system"](wire, concise_prefix + effect_block)
        assert request["messages"][1] == wire["messages"][1] and request["max_tokens"] == 4096
        assert request["model"] == "qwen3.8-flash" and cross.ext.ALIAS == request["model"]
        cross.validate_online(card, request)
        lines = effect_block.removeprefix("<memories>").strip().removesuffix("</memories>").strip().splitlines()
        sources = {s["text"]: s for s in card["sources"]}
        assert all(line.startswith("- ") and line[2:] in sources for line in lines)
        guidance = json.loads(wire["messages"][1]["content"]).get("selected_memory_use_guidance", [])
        assert [g["memory_position_1_based"] for g in guidance] == list(range(1,len(lines)+1))
        jobs[uid] = dict(request=request, evidence=[sources[line[2:]] for line in lines], guidance=guidance)
    assert len(jobs) == 30 and len(original["cards"]) == 31
    return dict(service=original["service"], cards=jobs, parent=cross.sha(original),
                limits={"GatePacketWriter":30, "BenchAttrs":180},
                files={p:cross.sha((here/p).read_bytes()) for p in ("fourth.py","PROTOCOL.md","run.sh")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("freeze","run"))
    action = parser.parse_args().action
    pin = prepare()
    cross.PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with cross.ext.PROBE.runner_lock(cross.RUN / "runner.lock"):
        path = cross.PRIVATE / "FROZEN.json"
        if action == "freeze":
            cross.ext.PROBE.freeze(path,pin)
        elif pin != cross.READ(path):
            raise ValueError("Frozen requests changed")
        elif not (cross.PRIVATE / "SETTLED.json").exists():
            cross.run(pin)
    print(len(pin["cards"]), cross.sha(pin))
