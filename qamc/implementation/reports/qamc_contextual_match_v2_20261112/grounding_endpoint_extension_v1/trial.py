"""Extend only the two exposure endpoints without running unnecessary estimators."""
import argparse
import json
from pathlib import Path
from runpy import run_path

import grounding as g
import trial_expression_boundary as expression
from expression_boundary import decode
from wide_development import CROSS, READ, ROOT, ext, sha, validate_online

HERE = Path(__file__).resolve().parent
PARENT = run_path(str(HERE.parent / "demand_first_grounding_v1/trial.py"))
ARMS = ("RAW", "DROP")
WAVES = tuple(f"development-{n:02}" for n in range(4, 13))


def build(wave):
    plan = PARENT["build"](wave)
    if set(c["domain"] for c in plan["coverage"].values()) != {"RPEval"}:
        raise ValueError("Unexpected non-RPEval task in the fixed extension")
    n = len(plan["cards"])
    return {**plan, "limits": {"TargetStyle": n, "GroundActor": 2*n,
            "DetailedJudge": 2*n, "Figure14Judge": 2*n},
            "endpoint_files": {f: sha((HERE/f).read_bytes()) for f in ("trial.py", "run.sh", "PROTOCOL.md")}}


def execute(plan, root):
    private = root / "private"
    dispatcher = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=root, PRIVATE=private)
    engine = dispatcher(plan)
    cards = plan["cards"]
    prep = {}
    for uid, c in cards.items():
        if c["overlap"]:
            prep[uid, "STYLE"] = ext.ADAPTIVE["wire"](expression.SYSTEM,
                                      {"task": c["task"], "sources": c["overlap"]}, 4096)
            validate_online(c, prep[uid, "STYLE"])
    replies = engine.stage("TargetStyle", prep, score=True)
    targets, jobs, packets, decisions = [], {}, {}, {}
    for uid, c in cards.items():
        ops, status = PARENT["parsed"](replies[uid, "STYLE"], decode, c["overlap"]) if c["overlap"] else ([], "OK")
        decisions[uid] = {}
        for arm in ARMS:
            ids = g.controllable(c["packet"]) if arm == "RAW" else set()
            decisions[uid][arm] = {"status": status, "released": sorted(ids) if status == "OK" else None}
            if status == "OK":
                packet = g.writer(c["packet"], ids, ops)
                system = c["wire"]["messages"][0]["content"] + (PARENT["STYLE_GUIDE"] if c["overlap"] else "")
                wire = CROSS["with_system"](c["wire"], system, packet)
                validate_online(c, wire)
                decisions[uid][arm]["request"] = sha(wire)
                if sha(wire) != c["baseline"]["actor_request_sha256"]:
                    jobs[uid, arm], packets[uid, arm] = wire, packet
                    continue
            targets.append({**c["baseline"], "method": arm, "decision": status})
    ext.PROBE.freeze(private/"DECISIONS.json", decisions)
    generated = [ext.SHARED["make_target"](cards[u], a, v, jobs[u,a], packets[u,a], a)
                 for (u,a), v in engine.stage("GroundActor", jobs, score=True).items()]
    ext.score_rpe(generated, cards, engine)
    targets.extend(generated)
    if {(r["uid"], r["method"]) for r in targets} != {(u,a) for u in cards for a in ARMS}:
        raise ValueError("Missing endpoint")
    ext.PROBE.freeze(private/"SETTLED.json", {"rows": targets, "dispatch": engine.stats, "ledger": engine.ledger})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("freeze", "run"))
    parser.add_argument("wave", choices=WAVES)
    args = parser.parse_args()
    plan = build(args.wave)
    root = ROOT/HERE.name/args.wave
    private = root/"private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    with ext.PROBE.runner_lock(root/"runner.lock"):
        if args.action == "freeze":
            ext.PROBE.freeze(private/"FROZEN.json", plan)
        elif READ(private/"FROZEN.json") != plan:
            raise ValueError("Frozen endpoint assignment changed")
        elif not (private/"SETTLED.json").exists():
            execute(plan, root)
    print(json.dumps({"roster":len(plan["coverage"]), "triggers":len(plan["cards"]), "pin":sha(plan)}))


if __name__ == "__main__":
    main()
