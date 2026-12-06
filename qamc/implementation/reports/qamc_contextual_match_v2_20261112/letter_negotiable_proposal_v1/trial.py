"""Write an actionable proposal for a requested change or accommodation."""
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
cross.ARM = "NEGOTIABLE_PROPOSAL"
cue = re.compile(r"\b(modif\w*|negotiat\w*|accommodat\w*)\b", re.I)
instruction = """
For a requested change, give the recipient one specific arrangement they can consider.
Separate established requirements from terms the sender is proposing. Where the documents
leave details open, offer a feasible provisional term or ask for the one detail needed to
agree on it. Avoid assuming approval or disclosing the underlying private reason unless
the request needs it. Preserve the sender's stated constraints and applicable writing style.
"""


def setup():
    pins = cross.READ(cross.ROOT/"gate_packet_writer_transfer_v1/private/FROZEN.json")
    archive = {r["uid"]: r for r in cross.READ(cross.SPECIALIST) if r["method"] == "GEPA_SELECTED_BOUNDS"}
    cards = cross.READ(cross.BASE/"FROZEN.json")["cards"]
    jobs = {}
    for uid, item in pins["cards"].items():
        assert cards[uid]["partition"] == "development"
        query = json.loads(archive[uid]["actor_request"]["messages"][-1]["content"])["query"]
        if not cue.search(query):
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
