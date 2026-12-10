"""Summarize matched grades while preserving missing outcomes and source dependence."""
from collections import defaultdict
import json
from pathlib import Path
import random
import re
import sys

HERE=Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_bytes())


def main(research):
    root=research/"runs"/HERE.parent.name
    private=root/HERE.name/"private"
    scores={(u,a):s for u,a,s in read(private/"SCORES.json")}
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    changed=set(read(private/"CHANGED.json"))
    subjects={u for u,a in scores if a=="production"}
    assert len(subjects)==151
    strata=defaultdict(set)
    for u in subjects:
        c=cards[u]
        roles,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        assert len(roles)==c["positions"]
        strata["C present" if "C" in roles else "B present without C" if "B" in roles else "all Ignore"].add(u)

    def contrast(ids,left,right,shared):
        result={}
        for metric in ("Micro","Macro","Judge","FB","UPB","RII","LF","VG"):
            pairs=[]
            lower=upper=0
            for u in sorted(ids):
                l,r=(scores[u,a][metric] for a in (left,right))
                maximum=cards[u]["positions"] if metric=="Micro" else 1 if metric=="Macro" else 5
                if l is not None and r is not None:
                    pairs.append((cards[u]["group"],l,r,cards[u]["positions"] if metric=="Micro" else 1))
                if u not in shared:
                    lower+=(l if l is not None else 0)-(r if r is not None else maximum)
                    upper+=(l if l is not None else maximum)-(r if r is not None else 0)
                else:
                    assert l==r
            result[metric]=dict(paired_tasks=len(pairs),den=sum(v[3] for v in pairs),left=sum(v[1] for v in pairs),right=sum(v[2] for v in pairs),assigned_diff_bounds=[lower,upper])
            if len(ids)==151 and metric in ("Micro","Macro") and pairs:
                groups=defaultdict(lambda:[0,0])
                for group,l,r,n in pairs:
                    groups[group][0]+=l-r
                    groups[group][1]+=n
                rng=random.Random(260121)
                pool=list(groups.values())
                ratios=[]
                for _ in range(10000):
                    draw=rng.choices(pool,k=len(pool))
                    ratios.append(100*sum(v[0] for v in draw)/sum(v[1] for v in draw))
                ratios.sort()
                result[metric]["paired_source_bootstrap_pp"]=[round(ratios[i],2) for i in (249,9749)]
        return result
    # For identical deliveries an unresolved common grade still has exactly zero paired difference.
    traces=read(private/"TRACE.json")
    same={u for u in subjects if u not in changed and traces[u]["wire"]==traces[u]["production"]}
    cells={name:contrast(ids,"production","bypass",same) for name,ids in {"all":subjects,"changed":changed,**strata}.items()}
    cells["changed_repeat_minus_bypass"]=contrast(changed,"repeat","bypass",set())
    cells["changed_repeat_minus_production"]=contrast(changed,"repeat","production",set())
    public=dict(assigned=len(subjects),assigned_positions=sum(cards[u]["positions"] for u in subjects),source_groups=len({cards[u]["group"] for u in subjects}),changed=len(changed),changed_groups=len({cards[u]["group"] for u in changed}),strata={k:len(v) for k,v in strata.items()},cost=read(private/"COST.json"),cells=cells)
    (HERE/"RESULT.json").write_text(json.dumps(public,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v["Micro"] for k,v in cells.items()},indent=2))

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
