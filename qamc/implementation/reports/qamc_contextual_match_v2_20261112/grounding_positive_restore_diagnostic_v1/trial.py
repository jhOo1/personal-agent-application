"""Single-source diagnostic. Not a deployable selection policy."""
import argparse
import json
from pathlib import Path
from runpy import run_path

import grounding
from wide_development import CROSS, READ, ROOT, ext, sha, validate_online

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PARENT = ROOT / "demand_first_grounding_v1/first94/private"
UID = "rpeval/formal_multi_v1/implicit/148"
CONDITIONS = {"RESTORE_SHOPPING": "M1", "RESTORE_COOKING": "M4"}


def build():
    old = READ(PARENT / "FROZEN.json")
    c = old["cards"][UID]
    decisions = READ(PARENT / "DECISIONS.json")
    if c["partition"] != "development" or old["service"] != ext.PROBE.read_reference()[1]:
        raise ValueError("Mismatched task or service")
    previous = decisions["arms"][UID]
    ops = decisions["preparation"][UID]["operations"]
    guide = run_path(str(HERE.parent / "demand_first_grounding_v1/trial.py"))["STYLE_GUIDE"]
    def make(ids):
        packet = grounding.writer(c["packet"], ids, ops)
        overlap = grounding.controllable(c["packet"]).intersection(c["packet"]["uses"].get("expression", {}))
        system = c["wire"]["messages"][0]["content"] + (guide if overlap else "")
        wire = CROSS["with_system"](c["wire"], system, packet)
        validate_online(c, wire)
        return wire, packet
    original, empty = make(set())
    if sha(original) != previous["DROP"]["writer_sha256"]:
        raise ValueError("Original DROP request not reproduced")
    cases = {}
    for arm, source_id in CONDITIONS.items():
        wire, packet = make({source_id})
        visible = {s["memory_id"] for s in empty["history"]}
        if {s["memory_id"] for s in packet["history"]} != visible | {source_id} or source_id in visible:
            raise ValueError("Expected exactly one restored source")
        if sha(wire) in {a.get("writer_sha256") for a in previous.values()}:
            raise ValueError("Previously tested selection")
        cases[arm] = {"wire": wire, "packet": packet}
    return {"parent": sha(old), "service": old["service"], "card": c, "conditions": cases,
            "limits": {"RestoreActor": 2, "DetailedJudge": 2, "Figure14Judge": 2},
            "code": {name: sha((HERE/name).read_bytes()) for name in ("trial.py", "PROTOCOL.md", "run.sh")}}


def run(plan):
    dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    engine = dispatcher(plan)
    cells = plan["conditions"]
    replies = engine.stage("RestoreActor", {(UID,a): x["wire"] for a,x in cells.items()}, score=True)
    rows = [ext.SHARED["make_target"](plan["card"], a, reply, cells[a]["wire"], cells[a]["packet"], a)
            for (_,a),reply in replies.items()]
    ext.score_rpe(rows, {UID: plan["card"]}, engine)
    ext.PROBE.freeze(PRIVATE/"SETTLED.json", {"rows": rows, "ledger": engine.ledger, "dispatch": engine.stats})


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("action", choices=("freeze", "run"))
    action = args.parse_args().action
    plan = build()
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action == "freeze":
            ext.PROBE.freeze(PRIVATE/"FROZEN.json", plan)
        elif READ(PRIVATE/"FROZEN.json") != plan:
            raise ValueError("Diagnostic freeze changed")
        elif not (PRIVATE/"SETTLED.json").exists():
            run(plan)
    print(json.dumps({"conditions": len(CONDITIONS), "digest": sha(plan)}))


if __name__ == "__main__":
    main()
