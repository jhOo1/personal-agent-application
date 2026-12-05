"""Write a short direct deliverable when the existing Gate guidance calls for brevity."""
from pathlib import Path
from runpy import run_path
from collections import Counter
import argparse
import json
import re

here = Path(__file__).resolve().parent
cross = run_path(str(here.parent / "letter_selector_writer_fourth_v1/fourth.py"))["cross"]
cross.RUN = cross.ROOT / here.name
cross.PRIVATE = cross.RUN / "private"
cross.ARM = "DIRECT_BREVITY"
cue = re.compile(r"\b(concise|brief|brevity|simple|succinct)\b", re.I)
instruction = """
When delivering this short message, write the requested description or request directly.
For a description, lead with the circumstances the recipient needs. For a request, state what the
recipient should do and keep the facts needed to act on it. Use plain sentences. Omit a lead-in
about writing the message. Tie dates, amounts and events only to the subject supported by the
source. Include a next step when the task calls for one. Preserve required style and formatting.
"""


def setup():
    pins = cross.READ(cross.ROOT/"gate_packet_writer_transfer_v1/private/FROZEN.json")
    archive = {r["uid"]: r for r in cross.READ(cross.SPECIALIST) if r["method"] == "GEPA_SELECTED_BOUNDS"}
    cards = cross.READ(cross.BASE/"FROZEN.json")["cards"]
    jobs = {}
    for uid, item in pins["cards"].items():
        assert cards[uid]["partition"] == "development"
        if not any(cue.search(g["use_instruction"]) for g in item["guidance"]):
            continue
        wire = archive[uid]["actor_request"]
        assert cross.sha(wire) == item["gate_wire"]
        before, marker, block = wire["messages"][0]["content"].rpartition("<memories>")
        assert marker and wire["model"] == "qwen3.8-flash"
        request = cross.CROSS["with_system"](wire, before + instruction + "\n" + marker + block)
        assert request["messages"][1:] == wire["messages"][1:]
        cross.validate_online(cards[uid], request)
        jobs[uid] = {**item, "request": request}
    assert len(pins["cards"]) == 31 and jobs
    return dict(service=cross.ext.PROBE.read_reference()[1], cards=jobs,
                limits={"GatePacketWriter":len(jobs),"BenchAttrs":6*len(jobs)},
                code=cross.sha((here/"trial.py").read_bytes()), roster=cross.sha(pins))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("freeze","run"))
    args = parser.parse_args()
    pin = setup()
    cross.PRIVATE.mkdir(exist_ok=True, parents=True)
    with cross.ext.PROBE.runner_lock(cross.RUN/"runner.lock"):
        path = cross.PRIVATE/"FROZEN.json"
        if args.action == "freeze":
            cross.ext.PROBE.freeze(path, pin)
        else:
            assert cross.READ(path) == pin
            if not (cross.PRIVATE/"SETTLED.json").exists():
                cross.run(pin)
    print("Triggered:", len(pin["cards"]))
