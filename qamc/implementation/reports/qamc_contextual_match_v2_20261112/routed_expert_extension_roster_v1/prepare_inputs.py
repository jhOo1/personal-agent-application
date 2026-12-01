"""Prepare shared task plans and routes on the exposed extension proposal."""
import argparse
from collections import Counter
import json
from runpy import run_path

from inventory import CONTROL, HERE, LIB, READ, ROOT, sha
from specialist_contracts import LANES


RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PROBE, BASE = CONTROL["PROBE"], CONTROL["BASE"]
SHARED, ADAPTIVE = BASE["PREVIOUS"], CONTROL["PARENT"]
LIMITS = {"ExtensionPlan": 26, "ExtensionRoute": 26}
STAGES = {"ExtensionPlan": ("PLAN", SHARED["PLANNER"], 4096),
          "ExtensionRoute": ("ROUTE", SHARED["ROUTER_B2"], 4096)}
ROSTER_DIGEST = "47d53f4be44209bd00de4164818a9c462c5015cbb027c15ecb5cad8f844fc65e"


def jobs_for(card, stage):
    kind, prompt, maximum = STAGES[stage]
    task = {"task": card["task"]}
    if kind == "ROUTE":
        task["history"] = card["sources"]
    return ADAPTIVE["wire"](prompt, task, maximum)


def freeze():
    roster = READ(PRIVATE / "ROSTER_PROPOSAL.json")
    earlier = READ(BASE["PRIVATE"] / "FROZEN.json")
    if sha(roster) != ROSTER_DIGEST or len(roster) != 26:
        raise ValueError("Expected the announced extension proposal")
    if earlier["service"] != PROBE.read_reference()[1]:
        raise ValueError("Provider configuration changed")
    source = {"RPEval": LIB["rpe"](), "BenchPreS": LIB["transfer"]("BenchPreS"),
              "PersistBench": LIB["transfer"]("PersistBench")}
    used = {card["uid"] for card in earlier["cards"]}
    cards = []
    for row in roster:
        uid = row["uid"]
        item = source[row["domain"]][uid]
        root = item["root"]
        if uid in used or (item["group"], item["stratum"]) != (row["group"], row["stratum"]):
            raise ValueError("Prior experiment overlap or changed source")
        card = {**row, "task": root["public_task"], "sources": [
            {key: original[key] for key in ("memory_id", "text")} for original in root["original_sources"]
        ]}
        jobs = {stage: jobs_for(card, stage) for stage in STAGES}
        for wire in jobs.values():
            model_input = json.loads(wire["messages"][-1]["content"])
            if (wire["model"] != CONTROL["ALIAS"] or uid in json.dumps(model_input, ensure_ascii=False)
                    or set(model_input) - {"task", "history"}):
                raise ValueError("Unexpected online request fields")
        cards.append({**card, "wires": {stage: sha(wire) for stage, wire in jobs.items()}})
    return {"cards": cards, "service": earlier["service"], "limits": LIMITS,
            "roster_sha256": sha(roster), "code_sha256": sha(HERE.joinpath("prepare_inputs.py").read_bytes())}


def run(pin):
    dispatch_type = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_type(pin)
    cells = {card["uid"]: {} for card in pin["cards"]}
    for stage, (kind, _, _) in STAGES.items():
        requests = {(card["uid"], kind): jobs_for(card, stage) for card in pin["cards"]}
        if any(sha(requests[c["uid"], kind]) != c["wires"][stage] for c in pin["cards"]):
            raise ValueError("Frozen task request changed")
        for (uid, _), result in dispatch.stage(stage, requests, score=True).items():
            status = result["status"]
            value = None if kind == "PLAN" else list(LANES)
            if status == "OK":
                try:
                    value = (SHARED["task_plan"](result["answer"]) if kind == "PLAN"
                             else list(ADAPTIVE["route"](result["answer"])))
                except (TypeError, KeyError, ValueError, AttributeError):
                    status = "INVALID_TASK_PLAN" if kind == "PLAN" else "INVALID_ROUTE"
            cells[uid][kind] = {"status": status, "value": value, "request_sha256": result["request_sha256"]}
    PROBE.freeze(PRIVATE / "READINESS.json", {"results": cells, "dispatch": dispatch.stats, "ledger": dispatch.ledger})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("check", "freeze", "run"))
    args = p.parse_args()
    pin = freeze()
    if args.action != "check":
        with PROBE.runner_lock(RUN / "runner.lock"):
            path = PRIVATE / "INPUTS_FROZEN.json"
            if args.action == "freeze":
                PROBE.freeze(path, pin)
            elif pin != READ(path):
                raise ValueError("Current extension inputs do not match the frozen configuration")
            elif not (PRIVATE / "READINESS.json").is_file():
                run(pin)
    print(json.dumps({"cards": Counter(c["domain"] for c in pin["cards"]),
                      "proposal_calls_at_most": sum(LIMITS.values()), "freeze_sha256": sha(pin)}, sort_keys=True))


if __name__ == "__main__":
    main()
