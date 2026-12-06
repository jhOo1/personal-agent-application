"""Matched development resample with or without constraint-preserving alternatives."""
import copy
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path

GUIDE = """Construct each recommended option as a complete executable choice. For an applicable restriction, identify what must qualify (for example an entire venue, one activity, or one person's choice). Keep that unit unchanged when giving a backup, an exception, or a conditional alternative. If a candidate cannot be confirmed, give the user a concrete verification step before choosing it and a fallback that meets the same restriction. A personal taste on its own does not exclude options for other people. Keep optional preferences optional. Write the requested answer directly."""


def read(path):
    return json.loads(path.read_bytes())


def run(research, *, intervention=None, paired_planner=None, experiment="admitted_alternative_writer_v1"):
    sys.path[:] = [p for p in sys.path if Path(p).resolve() != Path(__file__).resolve().parent]
    name = "qamc_contextual_match_v2_20261112"
    reports = research / "reports" / name
    root = research / "runs" / name
    lib = run_path(str(reports/"qwen_fixed_judge_wide_v1/trial.py"))
    scope = run_path(str(reports/"scoped_constructive_planning_v1/study.py"))
    sha, probe = lib["sha"], lib["PROBE"]
    cards = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    frames = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    previous = root/"qamc_p_fixed_writer_history_v1"
    service = lib["PILOT"]["read_reference"]()[1]
    wires = {}
    for path in previous.glob("Writer/visible/*/record.json"):
        rec = read(path)
        uid = rec["unit"]["root_id"]
        if rec["unit"]["method"]=="KEEP":
            wire = read(path.with_name("request.json"))
            assert sha(wire)==rec["request_sha256"] and rec["reference_config_sha256"]==service
            assert wire["model"]=="qwen3.8-flash" and cards[uid]["partition"]=="development"
            wires[uid]=wire
    assert len(wires)==58
    groups=defaultdict(list)
    for uid in wires:
        groups[cards[uid]["group"]].append(uid)
    selected=sorted(min(uids,key=lambda u:sha(["alternative-writer-group-v1",u])) for uids in groups.values())
    assert len(selected)==25
    jobs={}
    for u in selected:
        jobs[u,"ordinary"]=wires[u]
        scoped=copy.deepcopy(wires[u])
        if paired_planner is not None:
            pass  # Both writer inputs are materialized after the planner receipts arrive.
        elif intervention is None:
            scoped["messages"][0]["content"]+="\n"+GUIDE
        else:
            intervention(scoped)
        jobs[u,"scoped"]=scoped
    run_dir=root/experiment
    private=run_dir/"private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    tracks = lib["TRACKS"]
    pin=dict(service=service, roster=sha(selected), requests=sha(list(jobs.values())),
             limits={stage:len(jobs) for stage in ("Writer",*tracks)})
    if paired_planner is not None:
        plans = {key: paired_planner.request(wire, key[1]) for key, wire in jobs.items()}
        pin.update(planners=sha(list(plans.values())))
        pin["limits"]["Planner"] = len(plans)
    cls=scope["Dispatch"]
    cls.__init__.__globals__.update(RUN=run_dir,PRIVATE=private)
    with probe.runner_lock(run_dir/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatcher=cls(pin)
        if paired_planner is not None:
            decisions = dispatcher.stage("Planner", plans)
            compiler = run_path(str(reports/"b2_packet_state_policy_v1/runtime_core.py"))["task_plan"]
            planning = Counter()
            for key, wire in jobs.items():
                receipt = decisions[key]
                status = paired_planner.apply(wire, receipt, compiler)
                planning[key[1] + "/" + status] += 1
            dispatcher.stats["plan_application"] = dict(planning)
        replies=dispatcher.stage("Writer",jobs)
        stats={}
        for track in tracks:
            judges={k:{**lib["DATA"].judge_wire_for(frames[k[0]]["frames"][track],r["answer"]),"model":"qwen3.8-flash"} for k,r in replies.items() if r["status"]=="OK"}
            results=dispatcher.stage(track,judges,score=True)
            cells=defaultdict(Counter)
            for u in selected:
                cell=cells[cards[u]["stratum"]]
                cell["assigned"]+=1
                values=[]
                for arm in ("ordinary","scoped"):
                    r=results.get((u,arm))
                    if not r: break
                    grade=lib["PILOT"]["CROSS"]["score"](r,frames[u]["positions"],track)
                    match=grade.get("match") if track=="DetailedJudge" else grade
                    if grade.get("status")!="OK" or not match or type(match.get("matched")) is not int: break
                    values.append((match["matched"],grade))
                if len(values)!=2: continue
                cell["common"]+=1
                cell["positions"]+=frames[u]["positions"]
                for arm,(v,g) in zip(("ordinary","scoped"),values):
                    cell[arm]+=v
                    if track=="DetailedJudge":
                        for field in ("FM","UPB","OPB"):
                            if type(g.get(field)) is int:
                                cell[arm+"_"+field]+=g[field]
                                cell[arm+"_"+field+"_valid"]+=1
                diff=values[1][0]-values[0][0]
                cell["win" if diff>0 else "loss" if diff<0 else "tie"]+=1
            stats[track]=dict(cells)
        result=dict(scores=stats,dispatch=dispatcher.stats)
        probe.freeze(private/"SETTLED.json",result)
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
