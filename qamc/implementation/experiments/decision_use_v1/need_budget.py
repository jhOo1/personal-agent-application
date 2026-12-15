"""Matched writes: paired policies with exact integration of ties and clustered uncertainty."""
import sys
import json
import math
from hashlib import sha256
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
from random import Random

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from need_results import reconstruct, require, FIELDS, SEED, DRAWS, quantiles, validate_single
from need_priority import Review, allocate, priority

RULES=("rank","need","linked","binary","binary_linked","joint")
WRITERS=("rescue","optional")
INPUTS="e10975a62631e2855425c8eb606803690ec3f3d28499626297d91fe807a0ad26"
ROSTER="f7a0c550edf982cfa274d34341c26ebe5cea76b1f2165e2c50c0e3f7f280bb8b"


def heldout(ledger):
    require(ledger["version"]=="6b8a61e7f9ae1ac3fc3659b8d0bd63f2f34733f2f26823f4d701fc6b2bf3e392", "Wrong held-out version")
    require(ledger.get("inputs")==INPUTS and ledger.get("model")=="glm-5.3-flash", "Wrong panel or reviewer")
    meta=sorted((r["key"],r["group"],r["order"],r["grade"]) for r in ledger["rows"])
    require(sha256(json.dumps(meta,separators=(",",":")).encode()).hexdigest()==ROSTER,
            "Changed roster, group, order or need")
    rows=[]
    for item in ledger["rows"]:
        r=dict(item,n=1)
        order,n=r["order"],r["grade"]
        require(order in ("BAC","BCA",None) and (order is not None or n is None),"Missing rank")
        require(("scores" in r)==(order=="BCA" or n in (1,2)),"Invalid selection")
        if "scores" in r:
            scores=r.pop("scores")
            require({"base","optional"}<=set(scores) and set(scores)<={"base","existing","optional","repair","public"}
                    and ("repair" in scores)==("public" in scores)==(order=="BAC" and n==2), "Bad arm")
            for s in scores.values():
                validate_single(s)
            r.update(scores)
            r.update(existing=scores.get("existing",scores["base"]),
                     rescue=scores.get("existing",scores["optional"]),linked="existing" in scores)
        rows.append(r)
    require(len(rows)==len({r["group"] for r in rows})==len({r["key"] for r in rows})==361,"Wrong roster")
    return rows


def item(r):
    return Review(r["key"],r["order"],r["grade"],r.get("linked",False))


def gain(r,writer="rescue",field="Macro"):
    return r[writer][field]-r["base"][field]


def policy(rows,mode,k,writer="rescue",expected=True):
    pool={r["key"]:r for r in rows if r["order"]}
    ps=allocate([item(r) for r in pool.values()],k,mode,expectation=expected)
    target=allocate([item(r) for r in pool.values()],k,"joint",expectation=expected)
    distance=sum(abs(ps.get(key,0)-target.get(key,0)) for key in ps.keys()|target.keys())
    def total(fn):
        return round(float(sum(p*fn(pool[key]) for key,p in ps.items())),6)
    return dict(writes=int(sum(ps.values())),joint_l1=round(float(distance),6),
                gain=total(lambda r:gain(r,writer)>0),
                loss=total(lambda r:gain(r,writer)<0),
                delta={f:total(lambda r:gain(r,writer,f)) for f in FIELDS})


def quota(rows):
    bca=[r for r in rows if r["order"]=="BCA"]
    return min(sum(r["linked"] for r in bca),sum(bool(r["grade"]) for r in bca))


def action(r,which):
    if which not in ("original","rank","binary","free","repair","public"):
        raise ValueError("Unknown full policy")
    if r["order"]=="BCA":
        if which=="original":
            return "existing" if r["linked"] else None
        if which=="rank" or r["grade"]:
            return "rescue"
    if r["order"]=="BAC" and r["grade"]==2 and which in ("repair","public","free"):
        return "rescue" if which=="free" else which
    return None


def single(rows,which):
    pairs=[(r,a) for r in rows if (a:=action(r,which))]
    return dict(writes=len(pairs),gain=sum(gain(r,a)>0 for r,a in pairs),
                loss=sum(gain(r,a)<0 for r,a in pairs),
                delta={k:sum(gain(r,a,k) for r,a in pairs) for k in FIELDS})


def paired(rows,first,other,draws):
    by=defaultdict(list)
    totals=Counter()
    for r in rows:
        a,b=action(r,first),action(r,other)
        changes={k:(gain(r,a,k) if a else 0)-(gain(r,b,k) if b else 0) for k in FIELDS}
        totals.update(changes)
        by[r["group"]].append(changes["Macro"])
    groups=[(sum(v),len(v)) for _,v in sorted(by.items())]
    rng=Random(SEED)
    ci=[]
    for _ in range(draws):
        sample=rng.choices(groups,k=len(groups))
        ci.append(100*sum(g for g,_ in sample)/sum(n for _,n in sample))
    vals=[d for v in by.values() for d in v]
    positions=sum(r["n"] for r in rows)
    return dict(gain=vals.count(1),loss=vals.count(-1),ci_pp=quantiles(ci) if draws else [],
                difference={f:round(totals[f]*(100 if f in ("Micro","Macro") else 1)/
                            (positions if f=="Micro" else len(rows)),5) for f in FIELDS})


def breakdown(rows):
    by=defaultdict(list)
    for r in rows:
        if "rescue" in r:
            by[f'{r["order"]}_{r["grade"]}'].append(r)
    def tally(group):
        x=[gain(r) for r in group]
        return dict(n=len(x),wins=x.count(1),losses=x.count(-1),base=sum(r["base"]["Macro"] for r in group))
    return {cell:dict(all=tally(v),verified=tally([r for r in v if r["linked"]]),
                      fallback=tally([r for r in v if not r["linked"]])) for cell,v in sorted(by.items())}


def costs(ledger,receipts):
    """Uncapped execution after the shared draft. No scoring calls or unchosen candidates."""
    rows=heldout(ledger)
    scope={r["key"]:r for r in rows if r["order"]=="BCA"}
    require(receipts["inputs"]==INPUTS and set(receipts["scope_counts"])==set(scope)
            and set(receipts["answers"])=={r["key"] for r in rows if "base" in r}, "Receipt panel mismatch")
    for item in ledger["rows"]:
        if "scores" not in item:
            continue
        hashes=receipts["answers"][item["key"]]
        require(set(hashes)==set(item["scores"]), "Missing answer digest")
        seen={}
        for arm,digest in hashes.items():
            require(len(digest)==64 and seen.setdefault(digest,item["scores"][arm])==item["scores"][arm],
                    "Invalid or inconsistently scored answer")
    out={}
    for mode in ("original","rank","binary"):
        totals={stage:Counter() for stage in ("screen","compiler","write")}
        for key,r in scope.items():
            charges=receipts["scope_counts"][key]
            if mode=="binary":
                totals["screen"].update(charges["screen"])
                if not r["grade"]:
                    continue
            totals["compiler"].update(charges["compiler"])
            if action(r,mode):
                totals["write"].update(charges["write"])
        out[mode]=dict(**totals,total=sum(totals.values(),Counter()))
    return out


def resample(rows,draws):
    # Recompute the eligibility/verified-link cap in each resample. Avoid fitting a cutoff.
    by=defaultdict(list)
    for r in rows:
        by[r["group"]]
        if r["order"] and (r["order"]=="BCA" or r["grade"]):
            rv=item(r)
            use=rv.order=="BCA"
            by[r["group"]].append((use and rv.linked,use and bool(rv.grade),gain(r),
                                    [priority(rv,m) for m in RULES]))
    population=[(by[g],n) for g,n in sorted(Counter(r["group"] for r in rows).items())]
    rng=Random(SEED)
    draws_by=defaultdict(list)
    for _ in range(draws):
        totals=[[0,0,0,0] for m in RULES]
        admitted=linked=n=0
        for batch,size in rng.choices(population,k=len(population)):
            n+=size
            for verified,selected,net,levels in batch:
                linked+=verified
                admitted+=selected
                for t,x in zip(totals,levels):
                    if x:
                        t[x-1]+=1
                        t[x+1]+=net
        k=min(linked,admitted)
        gains=[(min(k,b)*v/b if b else 0)+(min(max(k-b,0),a)*u/a if a else 0)
               for a,b,u,v in totals]
        for key,x in zip(RULES[:-1],gains[:-1]):
            draws_by[key].append(100*(gains[-1]-x)/n)
    return {m:quantiles(vals) for m,vals in draws_by.items()}


def report(rows,draws=DRAWS):
    k=quota(rows)
    size=sum(r["order"]=="BCA" for r in rows)
    counts=Counter(f'{r["order"]}_{r["grade"]}' for r in rows if r["order"])
    matched={writer:{mode:policy(rows,mode,k,writer) for mode in RULES} for writer in WRITERS}
    caps=sorted({math.ceil(size*x/4) for x in range(1,5)})
    curves={str(cap):{mode:policy(rows,mode,cap) for mode in RULES} for cap in caps}
    arms=["original","rank","binary","free"]
    if any("repair" in r for r in rows):
        arms+=["repair","public"]
    full={m:single(rows,m) for m in arms}
    comps=[("binary","original"),("binary","rank")]
    if "repair" in arms:
        comps.extend([("repair","binary"),("repair","public"),("repair","free")])
    return dict(n=len(rows),positions=sum(r["n"] for r in rows),groups=len({r["group"] for r in rows}),
                cells=dict(sorted(counts.items())),by_need=breakdown(rows),
                contrasts={a+"_vs_"+b:paired(rows,a,b,draws) for a,b in comps},
                k=k,full=full,matched=matched,curve=curves,
                realized={m:policy(rows,m,k,expected=False) for m in RULES},
                intervals=resample(rows,draws) if draws else {})


def display(name,t):
    print(name,t["n"],"K",t["k"],t["cells"])
    for mode,arm in t["full"].items():
        print(mode,arm["writes"],arm["gain"],arm["loss"],arm["delta"])
    for name,stats in t["matched"].items():
        print(name,{m:r["delta"]["Macro"] for m,r in stats.items()})
    print("Joint minus each control, pp",t["intervals"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--held",type=Path)
    p.add_argument("--receipts",type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args=p.parse_args()
    if bool(args.held)!=bool(args.receipts):
        p.error("Provide both --held and --receipts for the new questions")
    ledger=json.loads(args.held.read_bytes()) if args.held else None
    inputs={"held":heldout(ledger)} if args.held else reconstruct()
    stats={name:report(rows) for name,rows in inputs.items()}
    if args.held:
        stats["held"]["uncapped_costs"]=costs(ledger,json.loads(args.receipts.read_bytes()))
        print("Uncapped costs",stats["held"]["uncapped_costs"])
    for name,t in stats.items():
        display(name,t)
    if args.save:
        args.save.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes())==stats,"Changed policy readout")
