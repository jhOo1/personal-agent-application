"""Reconstruct crossed intervention policies from locked, paired outcomes (no provider)."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from random import Random
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require, SEED, DRAWS, quantiles
from support_results import load
from unified_grading_results import recover, FIELDS
import intent_results as aux
import profile_completion_results as history
from need_gate import act

MODES = ("rank","joint","high","low","all","reverse")
WRITERS = ("existing","rescue","optional")
SCREEN = "f345c64d78086bdb7aaeb5daff59c582cdf0379240744ab471d4fe80c8d5c2e7"
OPTIONAL = "74cb23e49a70c68f0c513f6ec995e5056ee5dcc10777455c9ce61aae0e21e938"


def validate_single(scores):
    require(set(scores)==set(FIELDS)
            and all(type(scores[k]) is int for k in ("Micro","Macro"))
            and scores["Micro"]==scores["Macro"] in (0,1)
            and all(type(scores[k]) in (int,float) and 0<=scores[k]<=5
                    for k in FIELDS if k not in ("Micro","Macro")), "Invalid scores")


def reconstruct():
    screen, fresh = load("need_screen"),load("need_optional")
    require(screen["inputs"]==SCREEN and fresh["inputs"]==OPTIONAL, "Wrong panel")
    scores = {k:v["scores"]["optional"] for k,v in load("role_instruction")["rows"].items()}
    scores.update({k:v["scores"]["optional"] for k,v in load("advice_review")["rows"].items() if k not in scores})
    require(len(scores)==65 and len(fresh["rows"])==167 and not set(scores)&set(fresh["rows"]),
            "Overlapping alternatives")
    scores.update(fresh["rows"])
    votes = load("priority")
    rows = history.reconstruct(load("profile_completion"))
    _,candidate,routes = recover()
    panels = {"release":[], "auxiliary":[]}
    for r in rows + aux.prepare(load("intent"),load("intent_meta")):
        k = r["label"]
        release = "positions" in r
        record = votes.get(k,{}) if release else r
        base = r["scores"]["v41"]
        valid = record and aux.policy.should_read(record["action"],record["order"],1,"first")
        if release and routes.get(k)=="general":
            require(not valid,"General path overlap")
            base = candidate[k]["candidate"]
        pair = dict(key=k, group=r["question"], n=r.get("positions",1), base=base, order=None, grade=None)
        if valid:
            grade = screen["rows"][k]["need"]
            linked = r["changed"] if release else bool(r["groups"]["first"])
            compiled = r["scores"]["one_record" if release else "first"]
            optional = scores[k] if scores[k] is not None else base
            require(linked or compiled==base, "Unjustified rewrite")
            pair.update(order=record["order"], grade=grade, linked=linked, existing=compiled,
                        rescue=compiled if linked else optional, optional=optional)
            for item in (base,compiled,optional):
                validate_single(item)
        panels["release" if release else "auxiliary"].append(pair)
    require(set(scores)==set(screen["rows"]) and
            [sum(bool(r["order"]) for r in p) for p in panels.values()]==[124,108], "Wrong denominator")
    return panels


def chosen(r,mode):
    return bool(r["order"]) and act(r["order"],r["grade"],mode)


def result(rows,writer,mode):
    final = [r[writer] if chosen(r,mode) else r["base"] for r in rows]
    vals = [p["Macro"]-r["base"]["Macro"] for p,r in zip(final,rows)]
    changes = [r for r in rows if chosen(r,mode) and (writer!="existing" or r["linked"])]
    totals = {f:sum(item[f] for item in final) for f in FIELDS}
    means = {f:round(x*(100 if f in FIELDS[:2] else 1) /
                (sum(r["n"] for r in rows) if f=="Micro" else len(rows)),4) for f,x in totals.items()}
    return dict(allowed=sum(chosen(r,mode) for r in rows),writes=len(changes),wins=vals.count(1),
                losses=vals.count(-1),totals=totals,means=means)


def at_quota(rows,writer,signal,k):
    """Rank/grade alone, averaging uniformly within ties. Count the same number of writes."""
    by = defaultdict(list)
    for r in rows:
        if r["order"] and (writer!="existing" or r["linked"]):
            priority = int(r["order"]=="BCA") if signal=="rank" else (r["grade"] or 0)
            by[priority].append(r[writer]["Macro"]-r["base"]["Macro"])
    net = Fraction(0)
    for p in sorted(by,reverse=True):
        n=min(k,len(by[p]))
        net+=Fraction(n*sum(by[p]),len(by[p]))
        k-=n
    require(k==0,"Infeasible quota")
    return round(float(net),4)


def contrast(rows,a,b):
    def outcome(r,arm):
        return r[arm[0]]["Macro"] if chosen(r,arm[1]) else r["base"]["Macro"]
    by=defaultdict(list)
    for r in rows:
        by[r["group"]].append(outcome(r,a)-outcome(r,b))
    gains=[x for xs in by.values() for x in xs]
    groups=[(sum(t),len(t)) for _,t in sorted(by.items())]
    rng=Random(SEED)
    ci=[]
    for _ in range(DRAWS):
        draw=rng.choices(groups,k=len(groups))
        ci.append(100*sum(d for d,n in draw)/sum(n for d,n in draw))
    return dict(gain=gains.count(1),loss=gains.count(-1),pp=round(100*sum(gains)/len(rows),4),ci=quantiles(ci))


def report(rows):
    cells = defaultdict(list)
    for r in rows:
        if r["order"]:
            cells[r["order"]+"-"+str(r["grade"])].append(r)
    table={}
    for w in WRITERS:
        stats={m:result(rows,w,m) for m in MODES}
        quota={s:at_quota(rows,w,s,stats["joint"]["writes"]) for s in ("rank","grade")}
        gains={c:dict(n=len(part),net=sum(r[w]["Macro"]-r["base"]["Macro"] for r in part))
               for c,part in sorted(cells.items())}
        net=lambda m:stats[m]["totals"]["Macro"]
        require(net("joint")-net("high")==gains.get("BCA-1",{}).get("net",0) and
                net("joint")-net("low")==-gains.get("BAC-1",{}).get("net",0),"Bad marginal contrast")
        table[w]=dict(cells=gains,quota=quota,policies=stats)
    return dict(n=len(rows),questions=len({r["group"] for r in rows}),writers=table,
                paired={x+"_"+m:contrast(rows,("rescue","joint"),(x,m))
                        for x,m in [("existing","rank"),("rescue","rank"),("rescue","high"),
                                    ("rescue","low"),("optional","rank")]})


def display(name,data):
    print(name,data["n"],data["questions"])
    for w,d in data["writers"].items():
        print(w,"matched quota",d["quota"], "cell (n, net)",[(k,*v.values()) for k,v in d["cells"].items()])
        for m,a in d["policies"].items():
            print(m,a["writes"],a["wins"],a["losses"],a["totals"]["Macro"],*[a["means"][k] for k in FIELDS[2:5]])
    print(data["paired"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args=p.parse_args()
    data={k:report(rs) for k,rs in reconstruct().items()}
    require([d["writers"]["existing"]["policies"]["rank"]["totals"]["Macro"] for d in data.values()]
            ==[470,204],"Changed incumbent")
    for k,d in data.items():
        display(k,d)
    if args.save:
        args.save.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes())==data,"Changed results")
