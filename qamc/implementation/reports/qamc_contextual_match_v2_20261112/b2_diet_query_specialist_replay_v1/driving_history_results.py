"""Count joint two-template witnesses on crossed answers, retaining unknowns."""
from collections import Counter
import json
from driving_history_exchange import HERE,ROOT,RUN,TRACKS,KOREAN,read
from rank_local_results import match


def full(values, positions):
    if any(v is not None and v!=positions for v in values):
        return False
    return None if None in values else True


def summarize():
    study=read(RUN/"private/FROZEN.json")
    crossed=read(RUN/"private/SETTLED.json")["grades"]
    home=read(ROOT/"admission_rp_reference_v1/private/SETTLED.json")
    local=read(ROOT/"qamc_rank_local_support_v1/private/SETTLED.json")["grades"]
    cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    rows=[]
    for a,b in study["pairs"]:
        methods=("RP","LOCAL") if (a,b)==KOREAN else ("RP",)
        for method in methods:
            ends=[]
            for recipient in (a,b):
                n=cards[recipient]["positions"]
                original=[match(home[t]["cells"][recipient] if method=="RP" else local[t][recipient]["LOCAL"],t) for t in TRACKS]
                swapped=[match(crossed[t][recipient][method],t) for t in TRACKS]
                ends.append(dict(n=n,home=original,swapped=swapped,H=full(original,n),S=full(swapped,n)))
            x,y=ends
            if (x["H"] is True and y["S"] is True) or (y["H"] is True and x["S"] is True):
                outcome="shared_witness"
            elif x["H"] and y["H"] and x["S"] is False and y["S"] is False:
                outcome="both_home_only"
            elif any(e[k] is None for e in ends for k in ("H","S")):
                outcome="unknown"
            else:
                outcome="other"
            identical_frame=all(cards[a]["score_frames"][t]==cards[b]["score_frames"][t] for t in TRACKS)
            rows.append(dict(identical_frame=identical_frame,method=method,discovery=(a,b)==KOREAN,
                             group=cards[a]["group"],ends=ends,outcome=outcome))
    result={}
    # Added after identifying identical recipient frames; retain the full registered roster above all slices.
    for name,subset in (("all_RP",[r for r in rows if r["method"]=="RP"]),
                        ("other_RP",[r for r in rows if r["method"]=="RP" and not r["discovery"]]),
                        ("distinct_frames_RP",[r for r in rows if r["method"]=="RP" and not r["identical_frame"]]),
                        ("identical_frames_RP",[r for r in rows if r["method"]=="RP" and r["identical_frame"]])):
        ends=[e for r in subset for e in r["ends"]]
        tracks={}
        for i,t in enumerate(TRACKS):
            paired=[e for e in ends if None not in (e["home"][i],e["swapped"][i])]
            tracks[t]=dict(tasks=len(paired),positions=sum(e["n"] for e in paired),
                           home=sum(e["home"][i] for e in paired),swapped=sum(e["swapped"][i] for e in paired))
        result[name]=dict(pairs=len(subset),groups=len({r["group"] for r in subset}),
                          outcomes=dict(Counter(r["outcome"] for r in subset)),
                          home_pass_counts=dict(Counter(sum(e["H"] is True for e in r["ends"]) for r in subset)),tracks=tracks)
    result["discovery"]={r["method"]:dict(outcome=r["outcome"],histories=r["ends"]) for r in rows if r["discovery"]}
    result["shared_empty"]=[[match(local[t][u]["EMPTY"],t) for t in TRACKS] for u in KOREAN]
    records=[read(p) for t in TRACKS for p in (RUN/t/"visible").glob("*/record.json")]
    result["physical"]=dict(count=len(records),status=dict(Counter(r["status"] for r in records)),
                            tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                            unknown_usage=sum(r.get("usage") is None for r in records))
    return result

if __name__=="__main__":
    print(json.dumps(summarize(),indent=2))
