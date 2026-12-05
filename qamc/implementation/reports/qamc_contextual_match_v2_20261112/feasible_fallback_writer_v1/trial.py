"""One-call development writer comparison on the entire 58-task admitted roster."""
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
    from copy import deepcopy
    roster = json.loads((ROOT/"qamc_p_fixed_writer_history_v1/private/SETTLED.json").read_bytes())["writers"]
    arms = {
        "GENERAL": "Compose the best complete answer for this user using the current task, facts and applicable history. Choose useful main recommendations and alternatives, make them concrete and consistent, and preserve important conditions throughout.",
        "FEASIBLE": "Construct choices in this order. From the request and admitted original evidence identify what each affected person or object must satisfy in this situation. Build a pool of feasible actions before ranking by softer preferences. Draw both main choices and every fallback from that same pool. If an essential property is unknown, make the action conditional on a concrete check and provide a feasible alternative when needed. Preserve compatible soft preferences, requested alternatives and factual details. Do not impose a personal condition on other people without evidence. Return only the usable answer.",
    }
    enrolled = {}
    for path in sorted((ROOT/"qamc_p_fixed_writer_history_v1/Writer/visible").glob("*/record.json")):
        unit = json.loads(path.read_bytes())["unit"]
        if unit["method"] != "KEEP":
            continue
        uid = unit["root_id"]
        wire = json.loads(path.with_name("request.json").read_bytes())
        enrolled[uid] = {}
        for arm, instruction in arms.items():
            value = deepcopy(wire)
            assert value["messages"][0]["role"] == "system"
            value["messages"][0]["content"] += "\n\n" + instruction
            enrolled[uid][arm] = value
    assert len(roster)==58 and set(roster)==set(enrolled)
    return enrolled

def run(study="feasible_fallback_writer_v1", wires=None):
    sys.path[:] = [p for p in sys.path if Path(p).resolve()!=HERE]
    from wide_inventory import CORE, CROSS, RANK
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    if wires is None:
        wires = json.loads(subprocess.check_output([sys.executable,str(HERE/"trial.py"),"prepare"]))
    archive = json.loads((ROOT/"figure17_memgate_wide_v1/private/FROZEN.json").read_bytes())
    assert read_reference()[1]==archive["service"]
    directory = ROOT/study
    private = directory/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    jobs = {(u,a):w for u,arms in wires.items() for a,w in arms.items()}
    assert all(w["model"]=="qwen3.8-flash" for w in jobs.values())
    pin = dict(service=archive["service"],study=study.upper(),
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
