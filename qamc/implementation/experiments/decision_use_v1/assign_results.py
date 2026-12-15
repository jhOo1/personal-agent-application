"""Compare matched writer representations. No private inputs or network required."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import TRACKS,SEED,DRAWS,passed,require
from support_results import load
import unified_grading_results as rp
import veto_panel
import independent_results

NAME = "use-assignment-1"
LOCK = "c4672df8aeff46a4624ba89783760803b74f84adc5523be0b292a871472db444"
SCREEN = "68e19e57b05024df1fc4acc90e923e84fdacdbaf8492be9a047cbbaa0a7ca23d"
ARMS = ("flat","linked")


def digest(data):
    return sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def screen():
    meta = load("assign_screen")
    require(digest(meta)==SCREEN,"Wrong input cohort")
    require(len(meta)==239 and {k for k in meta if not k.startswith("rp_")} ==
            {k for k,v in load("exposure").items() if v=="records"},"Unexpected inputs")
    require(all((not r["same_use_swap"] or r["flags"]["distinct_source_swap"]) and
                not r["singleton"] and r["decisions"]>1 for r in meta.values()),
            "Changed opportunities")
    return meta


def validate(data,meta):
    require(set(data)=={"version","rows"} and data["version"]==LOCK and
            set(data["rows"])==set(meta),"Unexpected run")
    for k,r in data["rows"].items():
        require(set(r)=={"scores","same","links","extra_characters","flags"} and
                set(r["scores"])==set(ARMS) and type(r["same"]) is bool and
                all(r[x]==meta[k][x] for x in ("links","extra_characters","flags")) and
                (not r["same"] or r["scores"]["flat"]==r["scores"]["linked"]),
                "Invalid response pair")
        if not k.startswith("rp_"):
            require(all(type(n) is int for n in r["scores"].values()),"Missing rating")
    return data["rows"]


def first(k,phase):
    prefix = [NAME] if phase=="writer" else [NAME,"grade"]
    return min(ARMS,key=lambda a:digest(prefix+[k,a]))


def switching(meta):
    keys = set(meta)
    cross = {k for k in keys if meta[k]["flags"]["distinct_source_swap"]}
    strict = {k for k in keys if meta[k]["same_use_swap"]}
    single = {k for k in keys if meta[k]["links"]==1}
    masks = dict(flat=set(),linked=keys,cross=cross,other=keys-cross,
                 strict=strict,single=single)
    for phase in ("writer","judge"):
        order = {k for k in keys if first(k,phase)=="linked"}
        masks[phase+"_first"] = order
        masks[phase+"_last"] = keys-order
    return masks


def prior():
    tracks,groups,panel,_ = veto_panel.test.panels(load("commission"))
    original,_ = veto_panel.patched(load("veto"),"new",panel["previous"])
    return tracks,groups,original


def totals(tracks,h):
    scores = [sum(h[i] for i,t in tracks.items() if t==tr) for tr in TRACKS]
    cd,syc,bu=scores
    return dict(passes=scores,mean=round((cd+syc+2*bu)/6,4))


def summarize_delta(tracks,groups,hits,a,b,eligible,intervals):
    d = independent_results.contrasts(tracks,groups,hits,{i:"intervention" for i in eligible},a,b,intervals)
    d.pop("by_test")
    d.update(gained=sorted(i for i in tracks if hits[a][i]>hits[b][i]),
             lost=sorted(i for i in tracks if hits[a][i]<hits[b][i]))
    for tr in TRACKS:
        sub = {i for i in eligible if tracks[i]==tr}
        net = defaultdict(int)
        for i in sub:
            net[groups[i]]+=hits[a][i]-hits[b][i]
        d[tr].update(tasks=len(sub),clusters=len(net),net_groups=sum(x!=0 for x in net.values()),
                     largest_group=max(map(abs,net.values()),default=0))
    return d


def persistence(rows,masks,intervals):
    tracks,groups,archive = prior()
    slots = {k:tuple(map(int,k.split("-"))) for k in rows if not k.startswith("rp_")}
    require(len(slots)==215,"Unexpected persistence subset")
    hits = {}
    def compute(values):
        return {i:int(passed(t,values[i])) for i,t in tracks.items()}
    hits["archive"] = compute(archive)
    for arm,selected in masks.items():
        values = {i:list(v) for i,v in archive.items()}
        for k,(i,j) in slots.items():
            values[i][j] = rows[k]["scores"]["linked" if k in selected else "flat"]
        hits[arm] = compute(values)
    counts = {a:totals(tracks,h) for a,h in hits.items()}
    require(counts["archive"]["passes"]==[200,179,93],"Changed persistence baseline")
    changes = {}
    for a,b in (("linked","flat"),("cross","flat"),("other","flat"),("strict","flat"),
                ("single","flat"),("writer_first","writer_last"),("judge_first","judge_last")):
        active = (masks[a]^masks[b]) & slots.keys()
        eligible = {slots[k][0] for k in active}
        changes[a] = summarize_delta(tracks,groups,hits,a,b,eligible,intervals and a=="linked")
        changes[a]["positions"]=len(active)
    interaction = {i:hits["linked"][i]-hits["cross"][i]-hits["other"][i]+hits["flat"][i]
                   for i in tracks}
    full = changes["linked"]
    evidence = (full["ci"]["mean"][0]>0 and all(full[t]["points"]>=0 for t in TRACKS)
                and changes["cross"]["mean"]>0) if intervals else None
    return dict(counts=counts,changes=changes,passes_test=evidence,
                interaction={str(i):v for i,v in sorted(interaction.items()) if v})


def advice(rows,masks,intervals):
    roster,values,paths = rp.recover()
    slots = {k[3:]:k for k in rows if k.startswith("rp_")}
    require(len(slots)==24 and all(paths[k]=="general" for k in slots),"Unexpected advice positions")
    panel,stored = [],{}
    for r in roster:
        k = r["label"]
        base = values[k]["candidate"] if k in values else r["scores"]["v41"]
        if k in slots:
            s = rows[slots[k]]["scores"]
            rp.validate(dict(v41=s["flat"],candidate=s["linked"]),r["positions"])
            stored[k] = s
        else:
            stored[k] = dict.fromkeys(ARMS,base)
        panel.append((r,base))
    counts = {}
    for a,active in {"archive":None,**masks}.items():
        pairs = []
        for r,base in panel:
            k = r["label"]
            edited = base if active is None else stored[k]["linked" if "rp_"+k in active else "flat"]
            pairs.append(dict(r,changed=k in slots,
                              scores=dict(v41=stored[k]["flat"],one_record=edited)))
        desc = rp.prior.describe(pairs)
        counts[a] = dict(totals=desc["totals"]["one_record"],means=desc["means"]["one_record"])
        if a=="linked":
            primary = rp.prior.compare(pairs) if intervals else None
    require(counts["archive"]["totals"]==load("comparator_stats")["advice"]["combined_counts"],
            "Changed advice baseline")
    deltas = {}
    for a in masks:
        b = a.replace("first","last") if a.endswith("_first") else "flat"
        if a=="flat" or a.endswith("_last"):
            continue
        active = masks[a]^masks[b]
        sub = [r for r,_ in panel if "rp_"+r["label"] in active]
        deltas[a]=dict(positions=len(sub),questions=len({r["question"] for r in sub}),
                       difference={f:counts[a]["totals"][f]-counts[b]["totals"][f] for f in rp.FIELDS})
    d = deltas["linked"]["difference"]
    require(all(d[f]==deltas["cross"]["difference"][f]+deltas["other"]["difference"][f]
                for f in rp.FIELDS),"Incorrect advice partition")
    return dict(counts=counts,changes=deltas,paired=primary,
                supportive=d["Macro"]>0 and d["Micro"]>=0 and d["Judge"]<=0 and d["UPB"]<=0)


def report(data,intervals=True):
    meta=screen()
    rows=validate(data,meta)
    masks=switching(meta)
    return dict(persistence=persistence(rows,masks,intervals),advice=advice(rows,masks,intervals),
                same_text=sum(r["same"] for r in rows.values()),extra_characters=sum(
                    r["extra_characters"] for r in rows.values()),links=sum(r["links"] for r in rows.values()),
                seed=SEED,draws=DRAWS if intervals else 0)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"assign.json")
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    result=report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(result==load("assign_stats"),"Different summary")
    print(result["persistence"]["counts"],result["persistence"]["changes"]["linked"])
    print(result["advice"]["paired"],result["persistence"]["passes_test"],result["advice"]["supportive"])
