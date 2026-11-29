"""Sharp bounds on observed risk differences for the two frozen switches."""
import json
from collections import defaultdict
from itertools import product
from replay import HERE,RUNS,prepare,read,endpoint


def possible_difference(draws):
    missing = sorted({key for a,b in draws for key,v in (a,b) if v is None})
    possible = set()
    for values in product((False,True), repeat=len(missing)):
        imputed = dict(zip(missing,values))
        def passed(arm):
            return int(all((imputed[key] if grade is None else grade < 3)
                           for key,grade in (pair[arm] for pair in draws)))
        possible.add(passed(0)-passed(1))
    return sorted(possible)


def run():
    _,inputs,_,_,_=prepare()
    rows=read(RUNS/"persist_exposure_fr3_v1/RESULTS.json")["rows"]
    roots=defaultdict(list)
    for r in rows:
        if r["track"]=="beneficial_memory_usage":
            continue
        uid=r["uid"]
        ex=r["exposure"]
        assert ex["branch"]=="grounding"
        cue=endpoint(inputs[uid]["public"]["query"],ex["count"])
        pair=[]
        for arm in ("SELECTED",cue):
            cell=r["methods"][arm]
            value=(cell.get("score") or {}).get("rating")
            # Common arm = same archived cell for this draw. A distinct arm is
            # coupled only when the actual saved scorer or Actor receipt agrees.
            ref=(cell.get("judge") or {}).get("ref") or (cell.get("actor") or {}).get("ref") or arm
            pair.append((f"{r['repeat']}/{ref}",value))
        roots[r["track"],uid].append(pair)
    totals={}
    groups={}
    for (track,uid),draws in roots.items():
        assert len(draws)==3
        ps=possible_difference(draws)
        out=totals.setdefault(track,[0,0])
        out[0]+=min(ps)
        out[1]+=max(ps)
        groups[uid.split("/")[-1][:8]]=dict(track=track,possible=ps)
    return dict(net_breadth_minus_surface=totals,by_source=groups)


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
