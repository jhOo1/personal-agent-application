"""Factor Grounding exposure and scoped formatting under the same writer on all tasks."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

import grounding
import trial_expression_boundary as expression
from wide_development import ARMS as BASE, CROSS, PRIVATE as WIDE_PRIVATE, READ, ROOT, RUN as WIDE
from wide_development import compact_wire, ext, sha, validate_online

HERE = Path(__file__).resolve().parent
PRIVATE = ROOT / HERE.name / "private"
RUN = PRIVATE.parent
FINISHER = run_path(str(HERE.parent / "routed_presentation_permission_v1/trial.py"))
GROUND = run_path(str(HERE.parent / "demand_first_grounding_v1/trial.py"))
ARMS = ("ORIGINAL", "DROP")
BLOCKS = ("first94", "development-03")
WAVES = FINISHER["WAVES"]


def prepare():
    base = READ(WIDE_PRIVATE / "FROZEN.json")
    service = ext.PROBE.read_reference()[1]
    if base["service"] != service:
        raise ValueError("Different service")
    index = expression.indexed_wires(service)
    control, historical, missing, triggered = {}, {}, {}, set()
    for part in BLOCKS:
        path = ROOT / "demand_first_grounding_v1" / part / "private"
        pin = READ(path / "FROZEN.json")
        if pin["parent"] != sha(base) or pin["service"] != service:
            raise ValueError("Grounding receipts use a different parent")
        decisions = READ(path / "DECISIONS.json")
        for u in pin["cards"]:
            if u in triggered:
                raise ValueError("Overlapping Grounding blocks")
            triggered.add(u)
            control[u] = (decisions["preparation"][u]["operations"], decisions["arms"][u]["DROP"])
        for row in READ(path / "SETTLED.json")["rows"]:
            if row["method"] == "DROP":
                historical[row["uid"]] = row
        missing.update({u: v["reason"] for u, v in pin["coverage"].items() if v["reason"] not in ("ELIGIBLE","UNCHANGED")})
    cards = {}
    for w in WAVES:
        index.update(CROSS["physical"](WIDE/w, "WideActor", service))
        data = READ(WIDE/w/"private/SETTLED.json")
        rows = {(r["uid"], r["method"]): r for r in data["rows"]}
        for uid in base["waves"][w]:
            c = base["cards"][uid]
            if c["partition"] != "development" or uid in cards or uid in missing:
                raise ValueError("Unexpected assignment or unavailable component evidence")
            orig = rows[uid, BASE[0]]
            receipt, wire, saved = index[orig["actor_request_sha256"]]
            if receipt["status"] != "OK" or READ(saved)["answer"] != orig["answer"]:
                raise ValueError("Cannot identify original request")
            packet = json.loads(wire["messages"][-1]["content"])
            compact = compact_wire(wire)
            validate_online(c, compact)
            if packet["task"] != c["task"] or packet["uses"] != orig["use_channels"]:
                raise ValueError("Changed task or capabilities")
            writer, dropped = compact, packet
            if (uid in triggered) != bool(grounding.controllable(packet)):
                raise ValueError("Unexpected trigger geometry")
            if uid in control:
                ops, choice = control[uid]
                if choice["decision"] == "OK":
                    dropped = grounding.writer(packet, set(), ops)
                    overlap = grounding.controllable(packet).intersection(packet["uses"].get("expression", {}))
                    suffix = GROUND["STYLE_GUIDE"] if overlap else ""
                    writer = CROSS["with_system"](compact, compact["messages"][0]["content"] + suffix, dropped)
                    validate_online(c, writer)
            policies = {"ORIGINAL": compact, "DROP": writer}
            stored = [orig]
            if (uid, BASE[1]) in rows:
                stored.append(rows[uid, BASE[1]])
            if uid in historical:
                stored.append(historical[uid])
            matches = {}
            for arm, request in policies.items():
                for r in stored:
                    if r["actor_request_sha256"] == sha(request):
                        if r["actor_status"] == "OK" and r["answer_sha256"] != sha(r["answer"]):
                            raise ValueError("Corrupt archived answer")
                        matches[arm] = r
                        break
            cards[uid] = {**c, "policies": policies, "packets": {"ORIGINAL": packet, "DROP": dropped},
                          "reused": matches}
    available = Counter(c["domain"] for c in cards.values())
    return {"parent": sha(base), "service": service, "cards": cards, "limits": {
        "CommonActor": 2*len(cards), "DetailedJudge": 4*available["RPEval"],
        "Figure14Judge": 4*available["RPEval"], "BenchAttrs": 48*available["BenchPreS"],
        "PersistNative": 4*available["PersistBench"]}, "code": {str(f.relative_to(HERE.parent)): sha(f.read_bytes())
            for f in [Path(__file__).resolve(), HERE/"run.sh", HERE/"PROTOCOL.md",
                      HERE.parent/"routed_presentation_permission_v1/trial.py", FINISHER["RENDER_FILE"],
                      HERE.parent/"demand_first_grounding_v1/grounding.py"]}}


def run(plan):
    cards = plan["cards"]
    dispatch_type = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    engine = dispatch_type(plan)
    jobs = {(u,a): c["policies"][a] for u,c in cards.items() for a in ARMS if a not in c["reused"]}
    new = engine.stage("CommonActor", jobs, score=True)
    targets, graded = [], []
    for uid,c in cards.items():
        for arm in ARMS:
            saved = c["reused"].get(arm)
            body = saved or ext.SHARED["make_target"](c, arm, new[uid,arm], jobs[uid,arm], c["packets"][arm], arm)
            answer = body.get("answer")
            rendered = answer
            if body["actor_status"] == "OK":
                orig = c["packets"]["ORIGINAL"]
                _, rendered = FINISHER["transform"](c["task"], c["sources"], orig["uses"],
                                      {s["memory_id"] for s in orig["history"]}, answer)
                if rendered != answer:
                    start = next((i for i,(x,y) in enumerate(zip(rendered,answer)) if x!=y),len(answer))
                    if rendered[start:start+2] != "**" or len(rendered)!=len(answer)+4:
                        raise ValueError("Unexpected edit shape")
                    end = rendered.index("**",start+2)
                    if rendered[:start]+rendered[start+2:end]+rendered[end+2:] != answer:
                        raise ValueError("Finisher changed the underlying text")
            for finishing, txt in (("PLAIN",answer),("STYLE",rendered)):
                row = {**body, "method": arm+"_"+finishing, "answer": txt,
                       "answer_sha256": sha(txt) if body["actor_status"]=="OK" else None,
                       "writer_answer_sha256": body.get("answer_sha256"), "added_emphasis": txt!=answer}
                if txt == answer and saved is not None:
                    targets.append(row)
                else:
                    row.update(score=None,scores={},raw_scores={},judge_statuses={},grade_origin="common_trial")
                    graded.append(row)
    ext.score_rpe(graded,cards,engine)
    for domain in ("BenchPreS","PersistBench"):
        ext.score_transfer(graded,domain,engine)
    targets.extend(graded)
    if len(targets) != 4*len(cards):
        raise ValueError("Missing logical row")
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",{"rows":targets,"dispatch":engine.stats,"ledger":engine.ledger})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("check","freeze","run"))
    args=parser.parse_args()
    plan=prepare()
    if args.action!="check":
        PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
        with ext.PROBE.runner_lock(RUN/"runner.lock"):
            if args.action=="freeze":
                ext.PROBE.freeze(PRIVATE/"FROZEN.json",plan)
            elif READ(PRIVATE/"FROZEN.json")!=plan:
                raise ValueError("Different frozen plan")
            elif not (PRIVATE/"SETTLED.json").exists():
                run(plan)
    fresh={sha(c["policies"][a]) for c in plan["cards"].values() for a in ARMS if a not in c["reused"]}
    print(json.dumps({"tasks":len(plan["cards"]), "distinct_unmatched_actor_wires":len(fresh),"digest":sha(plan)}))


if __name__=="__main__":
    main()
