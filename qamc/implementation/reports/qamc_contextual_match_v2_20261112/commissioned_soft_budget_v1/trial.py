"""Project the three frozen final writer arms and grade exact deliveries."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from support_budget import choose, transform

HERE=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_bytes())


def run(repo):
    base=Path("reports/qamc_contextual_match_v2_20261112")
    root=repo/"runs"/base.name
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    wires=json.loads(subprocess.check_output([sys.executable,"-P","-B",str(HERE/"capture.py")],cwd=repo))
    assert len(wires)==151
    groups=defaultdict(list)
    for uid,wire in wires.items():
        if choose(wire):
            groups[cards[uid]["group"]].append(uid)
    selected=sorted(min(us,key=lambda u:hashlib.sha256(("support-budget-roster-v1/"+u).encode()).digest()) for us in groups.values())
    assert sum(map(len,groups.values()))==37 and len(selected)==21
    jobs={(u,a):transform(wires[u],a) for u in selected for a in ("FULL","HASH","RANKED")}
    common=sum(jobs[u,"HASH"]==jobs[u,"RANKED"] for u in selected)
    assert common==7
    sys.path[:]=[p for p in sys.path if Path(p).resolve()!=HERE]
    from wide_inventory import CORE,CROSS,RANK
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    service=read_reference()[1]
    assert service==read(root/"b2_direct_packet_v1/private/FROZEN.json")["service"]
    spec=dict(service=service,requests=sorted((u,a,sha(w)) for (u,a),w in jobs.items()),
              limits={k:len(jobs) for k in ("Writer","DetailedJudge","Figure14Judge")})
    # Keep the frozen manifest JSON-native for exact restarts.
    spec=json.loads(json.dumps(spec))
    dest=root/HERE.name
    private=dest/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",spec)
        if (private/"SETTLED.json").is_file():
            return read(private/"SETTLED.json")
        klass=run_path(str(repo/base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        klass.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=klass(spec)
        answers=dispatch.stage("Writer",jobs)
        results={}
        for track in ("DetailedJudge","Figure14Judge"):
            grades=dispatch.stage(track,{key:dict(CORE.judge_wire_for(cards[key[0]]["score_frames"][track],r["answer"]),model="qwen3.8-flash")
                                         for key,r in answers.items() if r["status"]=="OK"},score=True)
            results[track]={}
            for u in selected:
                for a in ("FULL","HASH","RANKED"):
                    val=CROSS["score"](grades.get((u,a),{"status":"MISSING"}),cards[u]["positions"],track)
                    results[track].setdefault(u,{})[a]=val
        settled=dict(grades=results,stats=dispatch.stats,rows=selected,
                     delivered={a:sum(answers[u,a]["status"]=="OK" for u in selected) for a in ("FULL","HASH","RANKED")})
        probe.freeze(private/"SETTLED.json",settled)
        return settled


if __name__=="__main__":
    res=run(Path(sys.argv[1]).resolve())
    print(json.dumps({k:res[k] for k in ("stats","delivered")}))
