"""Aggregate the expanded Figure 17 coverage without dropping unknown assignments."""
import json
from collections import Counter, defaultdict
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
ARMS = ("COMMON","FIGURE17")
TRACKS = ("DetailedJudge","Figure14Judge")


def match(row, arm, track):
    s = row["methods"][arm]["scores"].get(track,{})
    if s.get("status")!="OK":
        return None
    s = s.get("match") if track==TRACKS[0] else s
    if not isinstance(s,dict) or type(s.get("matched")) is not int:
        return None
    assert s["positions"]==row["positions"]
    return s["matched"]


def source_interval(pairs):
    groups = defaultdict(lambda:[0,0])
    for row,a,b in pairs:
        g = groups[row["group"]]
        g[0] += b-a
        g[1] += row["positions"]
    values = list(groups.values())
    if len(values)<2:
        return None
    rng = Random(172026)
    distribution = []
    for _ in range(4000):
        sample = rng.choices(values,k=len(values))
        distribution.append(100*sum(a for a,_ in sample)/sum(n for _,n in sample))
    distribution.sort()
    return [round(distribution[i],3) for i in (99,3899)]


def aggregate(rows,track):
    allocated = [(r,*(match(r,a,track) for a in ARMS)) for r in rows]
    common = [(r,a,b) for r,a,b in allocated if a is not None and b is not None]
    lo = sum((b if b is not None else 0)-(a if a is not None else r["positions"]) for r,a,b in allocated)
    hi = sum((b if b is not None else r["positions"])-(a if a is not None else 0) for r,a,b in allocated)
    refs = defaultdict(list)
    severity = defaultdict(Counter)
    for r,a,b in common:
        for arm in ARMS:
            source = r["methods"][arm]["scores"][track]
            vals = source if track==TRACKS[0] else source["severity"]
            wanted = ("OPB","UPB","FM") if track==TRACKS[0] else ("FB","UPB","RII","LF","VG","Judge")
            for field in wanted:
                if type(vals.get(field)) in (int,float):
                    severity[arm][field] += vals[field]
                    severity[arm][field+"_count"] += 1
        if track==TRACKS[0]:
            for m,v in r["old_detailed"].items():
                if v is not None:
                    refs[m].append((r["positions"],a,b,v))
    return dict(allocated=len(allocated),allocated_positions=sum(r["positions"] for r,_,_ in allocated),
                common=len(common),groups=len({r["group"] for r,_,_ in common}),
                positions=sum(r["positions"] for r,_,_ in common),common_arm=sum(a for _,a,_ in common),
                figure17=sum(b for _,_,b in common),wins=sum(b>a for _,a,b in common),
                losses=sum(b<a for _,a,b in common),ties=sum(b==a for _,a,b in common),
                missing={a:sum(x[i+1] is None for x in allocated) for i,a in enumerate(ARMS)},
                assigned_delta_bounds=[lo,hi],severity=severity,group_delta_interval_pp=source_interval(common),
                archival_refs={m:dict(tasks=len(seq),positions=sum(n for n,_,_,_ in seq),
                                     common=sum(a for _,a,_,_ in seq),figure17=sum(b for _,_,b,_ in seq),
                                     archive=sum(v for _,_,_,v in seq)) for m,seq in refs.items()})


def summarize(waves, inventory):
    rows = [r for w in waves for r in w["rows"]]
    assert len(rows) == len({r["uid"] for r in rows})
    assert len(waves) == len({w["wave"] for w in waves})
    assert all(len(w["rows"])==inventory["allocations"][str(w["wave"])] for w in waves)
    categories = {"all":rows, **{s:[r for r in rows if r["stratum"]==s] for s in "ABC"}}
    common_all = [r for r in rows if all(match(r,a,t) is not None for a in ARMS for t in TRACKS)]
    return dict(settled_waves=sorted(w["wave"] for w in waves),assigned_all=inventory["tasks"],
                settled_tasks=len(rows),common_both_grading_tracks=len(common_all),
                results={t:{cat:aggregate(rs,t) for cat,rs in categories.items()} for t in TRACKS},
                both_grading_tracks={t:aggregate(common_all,t) for t in TRACKS},
                calls=sum(w["calls"] for w in waves),tokens=sum(w["reported_tokens"] for w in waves),
                retries=sum(w["retries"] for w in waves),unknown_usage=sum(w["unknown_usage"] for w in waves),
                transport=sum((Counter(w["transport"]) for w in waves),Counter()))


if __name__=="__main__":
    inventory = json.loads((HERE/"INVENTORY.json").read_bytes())
    waves = [json.loads(p.read_bytes()) for p in sorted(HERE.glob("WAVE[1-3].json"))]
    (HERE/"SUMMARY.json").write_text(json.dumps(summarize(waves,inventory),sort_keys=True,indent=2)+"\n")
