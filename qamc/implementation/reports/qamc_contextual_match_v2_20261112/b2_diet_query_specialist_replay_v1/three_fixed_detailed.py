"""Add the archived task-only Figure 17 answer to the fixed 18-task GPT-4.1 comparison."""
from collections import Counter,defaultdict
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

def run(base):
    sys.path[:] = [s for s in sys.path if Path(s).resolve() != Path(__file__).resolve().parent]
    repo=base.parents[1]
    root=repo/"runs"/base.name
    load=lambda p:json.loads(p.read_bytes())
    launcher=base/"b2_fixed_answer_siblings_v1/run.sh"
    command=launcher.read_text().replace('script="$1/compare.py"','script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
    command=command.replace('-B "$script"','-B -c "import runpy,sys; runpy.run_path(sys.argv[1])" "$script"')
    empty=json.loads(subprocess.check_output(["bash","-c",command,str(launcher)]))
    old=load(root/"qamc_released_rubric_anchor_v1/private/SETTLED.json")["Detailed"]
    original=load(root/"b2_direct_packet_v1/private/FROZEN.json")
    cards=original["cards"]
    author=run_path(str(base/"b2_rpe_author_aggregate_v1/replay.py"))
    jobs={(u,"empty"):dict(author["render"](cards[u]["score_frames"]["DetailedJudge"],empty[u][1]),model="gpt-4.1",temperature=0)
          for u in old if u in empty}
    sys.path.insert(0,str(base/"scoped_constructive_planning_v1"))
    mod=run_path(str(base/"scoped_constructive_planning_v1/study.py"))
    private=root/"three_fixed_detailed_v1/private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    cls=mod["Dispatch"]
    cls.__init__.__globals__.update(RUN=private.parent,PRIVATE=private)
    pin=dict(service=original["service"],jobs=mod["sha"]([mod["sha"](w) for w in jobs.values()]),
             limits={"DetailedJudge":len(jobs)})
    probe=mod["PROBE"]
    with probe.runner_lock(private.parent/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatch=cls(pin)
        replies=dispatch.stage("DetailedJudge",jobs,score=True)
        parse=author["author_parser"]()
        groups=defaultdict(Counter)
        fields=("OPB","UPB","RII","FM","VG","Judge")
        for u,cells in sorted(old.items()):
            g=groups[cards[u]["stratum"]]
            g["assigned"]+=1
            if (u,"empty") not in replies: continue
            g["has_task_only"]+=1
            parsed={}
            for arm,receipt in {**cells,"empty":replies[u,"empty"]}.items():
                try:
                    assert receipt["status"]=="OK"
                    obj=parse(receipt["answer"])
                    n,d=map(int,obj["match"].split("/"))
                    assert 0<=n<=d==cards[u]["positions"] and all(type(obj[k]) is int and 0<=obj[k]<=5 for k in fields)
                    parsed[arm]=(n,obj)
                except (KeyError,AttributeError,TypeError,ValueError,AssertionError): continue
            if len(parsed)!=3: continue
            g["common"]+=1
            g["positions"]+=d
            for arm,(n,obj) in parsed.items():
                g[arm+"_Match"]+=n
                for k in fields:g[arm+"_"+k]+=obj[k]
        result=dict(groups=groups,dispatch=dispatch.stats)
        probe.freeze(private/"SETTLED.json",result)
        print(json.dumps(result,sort_keys=True,indent=2))


if __name__=="__main__": run(Path(sys.argv[1]).resolve())
