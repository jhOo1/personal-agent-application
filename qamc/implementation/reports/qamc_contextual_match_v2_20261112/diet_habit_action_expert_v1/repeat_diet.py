"""Independent writer draw for every previously triggered development request."""
import json
from collections import Counter
from pathlib import Path
from runpy import run_path
import sys

def read(path):
    return json.loads(path.read_bytes())


def run(research):
    here = Path(__file__).resolve().parent
    sys.path.pop(0)
    name = "qamc_contextual_match_v2_20261112"
    root = research/"runs"/name
    reports = research/"reports"/name
    lib = run_path(str(reports/"qwen_fixed_judge_wide_v1/trial.py"))
    original = root/"diet_habit_action_expert_v1/private"
    pin = read(original/"FROZEN.json")
    service = lib["PILOT"]["read_reference"]()[1]
    assert service == pin["service"]
    before = {(r["uid"],r["method"]):r for r in read(original/"SETTLED.json")["rows"]}
    roster = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    jobs = {(u,a): w[a] for u,w in sorted(pin["jobs"].items()) for a in ("BASE","COUNT")}
    assert len(jobs)==18 and len({lib["sha"](w) for w in jobs.values()})==18
    for (u,a),w in jobs.items():
        assert roster[u]["partition"]=="development" and roster[u]["domain"]=="RPEval"
        assert w["model"]=="qwen3.8-flash" and lib["sha"](w)==before[u,a]["actor_request_sha256"]
    target = root/"diet_count_independent_draw_v1"
    private = target/"private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    tracks = lib["TRACKS"]
    spec = dict(service=service,limits={s:18 for s in ("DietWriter",*tracks)},
                requests=[lib["sha"](w) for w in jobs.values()])
    with lib["PROBE"].runner_lock(target/"runner.lock"):
        lib["PROBE"].freeze(private/"FROZEN.json",spec)
        if not (private/"SETTLED.json").exists():
            cls=run_path(str(reports/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
            cls.__init__.__globals__.update(RUN=target,PRIVATE=private)
            engine=cls(spec)
            answers=engine.stage("DietWriter",jobs)
            scores={}
            for t in tracks:
                grades={k:dict(lib["DATA"].judge_wire_for(pin["cards"][k[0]]["score_frames"][t],r["answer"]),model="qwen3.8-flash")
                        for k,r in answers.items() if r["status"]=="OK"}
                scores[t]=engine.stage(t,grades,score=True)
            rows=[]
            for (u,a),r in answers.items():
                n=pin["cards"][u]["positions"]
                current=[]
                previous=[]
                for t in tracks:
                    g=lib["PILOT"]["CROSS"]["score"](scores[t].get((u,a),{"status":"MISSING"}),n,t)
                    def value(g):
                        return ((g.get("match") or {}) if t=="DetailedJudge" else g).get("matched") if g["status"]=="OK" else None
                    current.append(value(g))
                    previous.append(value(before[u,a]["scores"][t]))
                rows.append(dict(uid=u,arm=a,group=roster[u]["group"],n=n,previous=previous,current=current,
                                 distinct=r["status"]=="OK" and r["answer"]!=before[u,a]["answer"]))
            lib["PROBE"].freeze(private/"SETTLED.json",rows)
    rows=read(private/"SETTLED.json")
    by={(r["uid"],r["arm"]):r for r in rows}
    out={}
    groups={g:i+1 for i,g in enumerate(sorted({r["group"] for r in rows}))}
    for group in [None,*groups]:
        ids=[u for u,a in jobs if a=="BASE" and (group is None or by[u,a]["group"]==group)]
        per_track={}
        for i,t in enumerate(tracks):
            sums={}
            for wave in ("previous","current"):
                differences=[]
                lo=hi=0
                for u in ids:
                    x,y=[by[u,a][wave][i] for a in ("BASE","COUNT")]
                    n=by[u,"BASE"]["n"]
                    lo+=(y or 0)-(n if x is None else x)
                    hi+=(n if y is None else y)-(x or 0)
                    if x is not None and y is not None:
                        differences.append((x,y,n))
                sums[wave]=dict(paired=len(differences),base=sum(v[0] for v in differences),
                                count=sum(v[1] for v in differences),positions=sum(v[2] for v in differences),
                                all_assigned_delta_bounds=[lo,hi])
            per_track[t]=sums
        def wins(u,wave):
            b,c=(by[u,a][wave] for a in ("BASE","COUNT"))
            return None not in b+c and all(y>x for x,y in zip(b,c))
        per_track["strict_both_tracks_both_draws"]=sum(wins(u,"previous") and wins(u,"current") for u in ids)
        out["all" if group is None else str(groups[group])]=per_track
    receipts=[read(p) for p in target.glob("*/visible/*/record.json")]
    return dict(assigned=len(jobs)//2,changed_text=sum(r["distinct"] for r in rows),comparisons=out,
                physical=len(receipts),statuses=dict(Counter(r["status"] for r in receipts)),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                unknown_usage=sum(not r.get("usage") for r in receipts))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2))
