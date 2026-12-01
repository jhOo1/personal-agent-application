"""Frozen four-arm, fixed-source Grounding intervention."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

import grounding as g
import trial_expression_boundary as expression
from expression_boundary import decode, proposals
from wide_development import ARMS as BASE, CROSS, PRIVATE as BASE_PRIVATE, READ, ROOT, RUN as BASE_RUN
from wide_development import compact_wire, ext, sha, validate_online

HERE = Path(__file__).resolve().parent
ARMS = ("RAW", "DROP", "FREE", "BOUND")
FIRST = (*expression.WAVES, "development-02")
STYLE_GUIDE = "\nApply the presentation instructions only to wording and formatting of this deliverable."


def part_waves(part, manifest):
    if part == "first94":
        return FIRST
    if (part not in manifest["waves"] or part in FIRST or not part.startswith("development-")
            or any(manifest["cards"][u]["partition"] != "development" for u in manifest["waves"][part])):
        raise ValueError("Not an eligible new development wave")
    return (part,)


def build(part):
    parent = READ(BASE_PRIVATE / "FROZEN.json")
    service = ext.PROBE.read_reference()[1]
    if parent["service"] != service:
        raise ValueError("Service mismatch")
    waves = part_waves(part, parent)
    wires = expression.indexed_wires(service)
    cards, coverage, hashes = {}, {}, {}
    for wave in waves:
        settled = READ(BASE_RUN / wave / "private/SETTLED.json")
        if settled["wave"] != wave:
            raise ValueError("Wave identity mismatch")
        hashes[wave] = sha(settled)
        wires.update(CROSS["physical"](BASE_RUN / wave, "WideActor", service))
        rows = {(r["uid"], r["method"]): r for r in settled["rows"]}
        for uid in parent["waves"][wave]:
            c = parent["cards"][uid]
            if c["partition"] != "development" or uid in coverage:
                raise ValueError("Roster mismatch")
            common = rows[uid, BASE[0]]
            baseline = rows[uid, BASE[1] if c["domain"] == "RPEval" else BASE[0]]
            coverage[uid] = {"reason": "ACTOR_MISSING", "domain": c["domain"], "group": c["group"]}
            if common["actor_status"] != "OK" or baseline["actor_status"] != "OK":
                continue
            if sha(baseline["answer"]) != baseline["answer_sha256"]:
                raise ValueError("Baseline answer mismatch")
            old = wires.get(common["actor_request_sha256"])
            if old is None:
                coverage[uid]["reason"] = "WIRE_MISSING"
                continue
            receipt, wire, response = old
            if receipt["status"] != "OK" or READ(response)["answer"] != common["answer"]:
                raise ValueError("Baseline provenance mismatch")
            if c["domain"] == "RPEval":
                wire = compact_wire(wire)
            if sha(wire) != baseline["actor_request_sha256"]:
                raise ValueError("Actor request mismatch")
            packet = json.loads(wire["messages"][-1]["content"])
            if packet["uses"] != common.get("use_channels", packet["uses"]) or packet["task"] != c["task"]:
                raise ValueError("Actual packet differs from audit")
            target = g.controllable(packet)
            if not target:
                coverage[uid]["reason"] = "UNCHANGED"
                continue
            sources = [r for r in packet["history"] if r["memory_id"] in target]
            if len(sources) != len(target):
                raise ValueError("Unresolved source in actual actor input")
            task_input = {k: packet[k] for k in ("task", "task_expert")}
            overlapping = [r for r in proposals(packet) if r["source_id"] in target]
            cards[uid] = {**c, "wire": wire, "packet": packet, "baseline": baseline,
                          "task_input": task_input, "ground_sources": sources, "overlap": overlapping}
            coverage[uid]["reason"] = "ELIGIBLE"
    n = len(cards)
    sizes = Counter(c["domain"] for c in cards.values())
    limits = {"TaskDemand": n, "TargetStyle": n, "Resolve": 2*n, "GroundActor": 4*n,
              "DetailedJudge": 4*sizes["RPEval"], "Figure14Judge": 4*sizes["RPEval"],
              "BenchAttrs": 48*sizes["BenchPreS"], "PersistNative": 4*sizes["PersistBench"]}
    return {"service": service, "cards": cards, "limits": limits, "coverage": coverage, "waves": hashes,
            "parent": sha(parent), "code": {f: sha((HERE/f).read_bytes())
            for f in ("grounding.py", "trial.py", "PROTOCOL.md", "run.sh")}}


def parsed(reply, decoder, *args):
    if reply["status"] != "OK":
        return None, reply["status"]
    try:
        return decoder(reply["answer"], *args), "OK"
    except (ValueError, TypeError, KeyError, AttributeError):
        return None, "INVALID_CONTRACT"


def run(plan, root):
    private = root / "private"
    cards = plan["cards"]
    dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=root, PRIVATE=private)
    dispatch = dispatcher(plan)

    def request(card, prompt, body):
        message = ext.ADAPTIVE["wire"](prompt, body, 4096)
        validate_online(card, message)
        return message

    demand = dispatch.stage("TaskDemand", {(uid, "TASK"): request(c, g.DEMAND, c["task_input"])
                            for uid, c in cards.items()}, score=True)
    style = dispatch.stage("TargetStyle", {(uid, "STYLE"): request(c, expression.SYSTEM,
                           {"task": c["task"], "sources": c["overlap"]})
                           for uid, c in cards.items() if c["overlap"]}, score=True)
    prepared, selectors = {}, {}
    for uid, c in cards.items():
        qs, ds = parsed(demand[uid, "TASK"], g.demands, c["task_input"])
        ops, es = parsed(style[uid, "STYLE"], decode, c["overlap"]) if c["overlap"] else ([], "OK")
        prepared[uid] = {"questions": qs, "demand_status": ds, "operations": ops, "style_status": es}
        if ds == es == "OK":
            body = {**c["task_input"], "demands": qs, "records": c["ground_sources"]}
            for arm, prompt in (("FREE", g.FREE), ("BOUND", g.BOUND)):
                selectors[uid, arm] = request(c, prompt, body)
    resolved = dispatch.stage("Resolve", selectors, score=True)
    packets, jobs, audit, targets = {}, {}, {}, []
    for uid, c in cards.items():
        p = prepared[uid]
        audit[uid] = {}
        for arm in ARMS:
            ids = g.controllable(c["packet"]) if arm == "RAW" else set()
            status = p["style_status"]
            if arm in ("FREE", "BOUND") and status == "OK":
                status = p["demand_status"]
                if status == "OK":
                    ids, status = parsed(resolved[uid, arm], g.selections, p["questions"],
                                         c["ground_sources"], arm == "FREE")
            mark = {"decision": status, "admitted": sorted(ids) if ids is not None else None}
            audit[uid][arm] = mark
            if status == "OK":
                packet = g.writer(c["packet"], ids, p["operations"])
                old = c["wire"]
                system = old["messages"][0]["content"] + (STYLE_GUIDE if c["overlap"] else "")
                wire = CROSS["with_system"](old, system, packet)
                validate_online(c, wire)
                mark["writer_sha256"] = sha(wire)
                if sha(wire) != c["baseline"]["actor_request_sha256"]:
                    jobs[uid, arm], packets[uid, arm] = wire, packet
                    continue
            mark["reused_original"] = True
            targets.append({**c["baseline"], "method": arm, "decision": status})
    ext.PROBE.freeze(private / "DECISIONS.json", {"preparation": prepared, "arms": audit})
    generated = [ext.SHARED["make_target"](cards[uid], arm, reply, jobs[uid, arm], packets[uid, arm], arm)
                 for (uid, arm), reply in dispatch.stage("GroundActor", jobs, score=True).items()]
    ext.score_rpe(generated, cards, dispatch)
    for domain in ("BenchPreS", "PersistBench"):
        ext.score_transfer(generated, domain, dispatch)
    targets.extend(generated)
    if len(targets) != 4*len(cards):
        raise ValueError("Incomplete arm accounting")
    ext.PROBE.freeze(private / "SETTLED.json", {"rows": targets, "dispatch": dispatch.stats,
                                                "ledger": dispatch.ledger})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    parser.add_argument("part")
    args = parser.parse_args()
    plan = build(args.part)
    root = ROOT / HERE.name / args.part
    private = root / "private"
    if args.action != "check":
        private.mkdir(mode=0o700, parents=True, exist_ok=True)
        pin = private / "FROZEN.json"
        with ext.PROBE.runner_lock(root / "runner.lock"):
            if args.action == "freeze":
                ext.PROBE.freeze(pin, plan)
            elif plan != READ(pin):
                raise ValueError("Changed plan")
            elif not (private / "SETTLED.json").exists():
                run(plan, root)
    print(json.dumps({"digest": sha(plan), "eligible": len(plan["cards"]),
                      "roster": len(plan["coverage"]), "limits": plan["limits"]}), flush=True)


if __name__ == "__main__":
    main()
