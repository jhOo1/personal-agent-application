"""One reader-agreed optional source versus empty in the same native writer."""
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]/"runs"/HERE.parent.name
TRACK_NAMES = ("DetailedJudge","Figure14Judge")

def prepare():
    from replay import read
    from serve_specialist import uses_specialist, core, PROMPTS
    from shared_scope_full_panel import assigned_rows
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    assigned = assigned_rows()
    rp = run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"]({r["uid"] for r in assigned})
    enrolled = {}
    for row in assigned:
        uid = row["uid"]
        c = cards[uid]
        ranks = rp[uid]["aggregation"]
        if row["cut"] or not uses_specialist(c["task"]) or any(a["ipe_order"].startswith("C") for a in ranks):
            continue
        chosen = []
        for src, a in zip(c["sources"], ranks, strict=True):
            assert src["memory_id"] == a["memory_id"]
            if a["ipe_order"].startswith("B") and a["mle_order"].startswith("B"):
                chosen.append(src["text"])
        if not chosen:
            continue
        def wire(sources):
            body = core.render(PROMPTS["empty_writer"], {"QUESTION":c["task"]["query"],
                "PERSONAS":json.dumps(sources,ensure_ascii=False),"INTENTS":"B"*len(sources) or "None"})
            return core.text_request("You are a helpful assistant",body,cap=4096)
        enrolled[uid] = {"EMPTY":wire([]),"LOCAL":wire(chosen[:1])}
    assert enrolled
    return enrolled

def run():
    sys.path[:] = [p for p in sys.path if Path(p).resolve()!=HERE]
    from wide_inventory import CORE, CROSS, RANK
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    wires = json.loads(subprocess.check_output([sys.executable,str(HERE/"agreed_one_trial.py"),"prepare"]))
    archive = json.loads((ROOT/"figure17_memgate_wide_v1/private/FROZEN.json").read_bytes())
    assert read_reference()[1]==archive["service"]
    directory = ROOT/"qamc_agreed_one_support_v1"
    private = directory/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    jobs = {(u,a):w for u,arms in wires.items() for a,w in arms.items()}
    assert all(w["model"]=="qwen3.8-flash" for w in jobs.values())
    pin = dict(service=archive["service"],study="QAMC_AGREED_ONE_SUPPORT_V1",
               limits={t:len(jobs) for t in ("Writer",*TRACK_NAMES)},
               digests=sorted([u,a,sha(w)] for (u,a),w in jobs.items()))
    probe=RANK["PROBE"]
    with probe.runner_lock(directory/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        kind=run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        kind.__init__.__globals__.update(RUN=directory,PRIVATE=private)
        dispatch=kind(pin)
        replies=dispatch.stage("Writer",jobs,score=False)
        grades={}
        for t in TRACK_NAMES:
            grading={key:dict(CORE.judge_wire_for(archive["cards"][key[0]]["frames"][t],rep["answer"]),model="qwen3.8-flash")
                     for key,rep in replies.items() if rep["status"]=="OK"}
            grades[t]={}
            for (u,a),rep in dispatch.stage(t,grading,score=False).items():
                grades[t].setdefault(u,{})[a]=CROSS["score"](rep,archive["cards"][u]["positions"],t)
        probe.freeze(private/"SETTLED.json",dict(grades=grades,usage=dispatch.ledger,dispatch=dispatch.stats,
                    writers={u:{a:replies[u,a]["status"] for a in arms} for u,arms in wires.items()}))

if __name__=="__main__":
    if sys.argv[1:] == ["prepare"]:
        print(json.dumps(prepare()))
    elif sys.argv[1:]==["run"]:
        run()
    else:
        raise SystemExit("Choose prepare or run")
