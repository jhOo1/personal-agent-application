"""Control answer length on the retained generalist branch, keeping every task packet fixed."""
import argparse
import json
from pathlib import Path
from runpy import run_path

from wide_development import ARMS, CROSS, PRIVATE as WIDE_PRIVATE, READ, ROOT, RUN as WIDE, compact_wire, ext, sha

HERE=Path(__file__).resolve().parent
RUN=ROOT/HERE.name
PRIVATE=RUN/"private"
ARM="BUDGET"
BUDGET="""
Aim for a ready-to-use answer of about 600 Chinese characters (about 250 words in English); use less
for a simple request. Spend that space on the actual decisions the user requested, concrete choices,
and conditions that materially affect them. If a condition applies to a venue, person or whole option,
keep it at that level when recommending an alternative. Omit repeated rationale and optional tips that
add no decision. Give every part or number of options explicitly requested, even if this requires
exceeding the suggested length. Return the complete answer, without mentioning the length target."""


def writer_request(short):
    return CROSS["with_system"](short,short["messages"][0]["content"]+BUDGET)


def prepare():
    wide=READ(WIDE_PRIVATE/"FROZEN.json")
    admitted=READ(ROOT/"ipe_admitted_generalist_v1/private/FROZEN.json")
    if sha(wide)!=admitted["parent"]:
        raise ValueError("Admission and development roster differ")
    pilot=READ(ROOT/"routed_native_actor_v1/private/FROZEN.json")["cards"]
    jobs={}
    for wave in wide["waves"]:
        if not wave.startswith("development"):
            continue
        folder=WIDE/wave/"private"
        results={(r["uid"],r["method"]):r for r in READ(folder/"SETTLED.json")["rows"] if r["uid"] in admitted["selected"]}
        fresh=folder/"WideActor_MANIFEST.json"
        wires={sha(v["request"]):v["request"] for v in READ(fresh)["units"]} if fresh.is_file() else {}
        cache=folder/"WideActor_ARCHIVE.json"
        for u,_,reply in READ(cache) if cache.is_file() else ():
            if u not in admitted["selected"]:
                continue
            f=(HERE.parents[2]/reply["archive"]).parent/"visible"/reply["archive_unit"]/"request.json"
            wire=READ(f)
            if sha(wire)!=reply["request_sha256"]:
                raise ValueError("Cannot bind cached user input")
            wires[sha(wire)]=wire
        for (u,a),row in results.items():
            if a!=ARMS[0] or admitted["selected"][u]!="G_SHORT" or not row["visible_ids"]:
                continue
            key=results[u,"G_SHORT"]["actor_request_sha256"]
            if u in pilot:
                short=pilot[u]["jobs"]["G_SHORT"]
            elif key in wires:
                short=wires[key]
            else:
                short=compact_wire(wires[row["actor_request_sha256"]])
            if sha(short)!=key or short["model"]!="qwen3.8-flash" or short["max_tokens"]!=8192:
                raise ValueError("Original generalist wire changed")
            request=writer_request(short)
            if u in jobs or request["messages"][1:]!=short["messages"][1:]:
                raise ValueError("Budget changed exposure or duplicated a task")
            jobs[u]=request
    if len(jobs)!=67:
        raise ValueError("Unexpected number of actual generalist branches")
    return {"service":wide["service"],"admission":sha(admitted),"jobs":jobs,
            "limits":{k:67 for k in ("BudgetWriter","DetailedJudge","Figure14Judge")},
            "files":{f:sha((HERE/f).read_bytes()) for f in ("budget_trial.py","run.sh","PROTOCOL.md")}}


def run(pin):
    cls=run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    dispatch=cls(pin)
    cards=READ(WIDE_PRIVATE/"FROZEN.json")["cards"]
    jobs={(u,ARM):v for u,v in pin["jobs"].items()}
    receipts=dispatch.stage("BudgetWriter",jobs,score=True)
    rows=[]
    for key,receipt in receipts.items():
        uid,arm=key
        wire=jobs[key]
        packet=json.loads(wire["messages"][1]["content"])
        rows.append(ext.SHARED["make_target"](cards[uid],arm,receipt,wire,packet,arm))
    ext.score_rpe(rows,cards,dispatch)
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",{"rows":rows,"dispatch":dispatch.stats,"ledger":dispatch.ledger})


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices=("freeze","run"))
    action=cli.parse_args().action
    pin=prepare()
    PRIVATE.mkdir(parents=True,mode=0o700,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action=="freeze":
            ext.PROBE.freeze(PRIVATE/"FROZEN.json",pin)
        elif pin!=READ(PRIVATE/"FROZEN.json") or pin["service"]!=ext.PROBE.read_reference()[1]:
            raise ValueError("Frozen generation inputs changed")
        elif not (PRIVATE/"SETTLED.json").exists():
            run(pin)
    print(json.dumps({"assigned":len(pin["jobs"]),"pin":sha(pin)}))
