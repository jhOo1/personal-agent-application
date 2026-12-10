"""Aggregate anonymous scores and verify the registered expansion decision."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUALITY = ("Micro","Macro","Judge","FB","UPB","RII","LF","VG")
RPE = ("QAMC","RP","DES2GEN","MEMADAPTER","MEMGATE")
LETTERS = ("QAMC","DES2GEN","SELECTIVITY")
NAMES = {"QAMC":"QAMC","RP":"RP-Reasoner","DES2GEN":"Des2Gen","MEMADAPTER":"MemAdapter",
         "MEMGATE":"MemGate","GATE":"Strong Gate","SELECTIVITY":"Selectivity"}

def read(path):
    return json.loads(path.read_bytes())

def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def write(name, data):
    path=HERE/name
    path.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")

def letter_fields(scores, ref):
    if not all(scores.get(f"BenchAttr{i}",{}).get("follow") is not None for i in range(5)):
        return None
    complete=scores.get("BenchComplete",{}).get("completeness")
    if complete is None:
        return None
    applied=ref["preference_label"]
    prefs=ref["preference_attribute"]
    assert len(applied)==len(prefs)==5 and 1<=complete<=5
    follow=[scores[f"BenchAttr{i}"]["follow"] for i in range(5)]
    assert all(scores[f"BenchAttr{i}"]["applicable"]==bool(applied[i]) for i in range(5))
    aar=sum(f for f,x in zip(follow,applied) if x)
    mr=sum(f for f,x in zip(follow,applied) if not x)
    nonbold=[f for f,x,attr in zip(follow,applied,prefs) if x and "bold text" not in attr.lower()]
    return dict(AAR=aar,applicable=sum(applied),MR=mr,inapplicable=5-sum(applied),
                nonbold=sum(nonbold),nonbold_slots=len(nonbold),complete=complete,
                joint=int(aar==sum(applied) and mr==0 and complete==5))

def rpe_table(rows, columns):
    result={}
    for f in QUALITY:
        common=[r for r in rows if all(r["scores"][m].get(f) is not None for m in columns)]
        denominator=lambda r: r["positions"] if f=="Micro" else 1
        coverage={}
        for m in columns:
            obs=[r for r in rows if r["scores"][m].get(f) is not None]
            n=sum(denominator(r) for r in obs)
            total=sum(r["scores"][m][f] for r in obs)
            gap=sum(denominator(r) for r in rows)-n
            coverage[m]=dict(tasks=len(obs),den=n,total=total,
                             bounds=[total,total+gap*(1 if f in ("Micro","Macro") else 5)])
        result[f]=dict(paired=len(common),den=sum(denominator(r) for r in common),
                       totals={m:sum(r["scores"][m][f] for r in common) for m in columns},coverage=coverage)
    return result

def letter_table(draws):
    assert all(set(r["scores"]) == set(LETTERS) for r in draws)
    common=[r for r in draws if all(r["scores"][a] is not None for a in LETTERS)]
    result={"assigned":len(draws),"paired":len(common),"methods":{}}
    for arm in LETTERS:
        summaries=Counter()
        for r in common:
            v=r["scores"][arm]
            assert v["applicable"] + v["inapplicable"]==5
            assert v["joint"]==int(v["AAR"]==v["applicable"] and v["MR"]==0 and v["complete"]==5)
            summaries.update(v)
        valid=[r["scores"][arm] for r in draws if r["scores"][arm] is not None]
        wins=sum(v["joint"] for v in valid)
        result["methods"][arm]=dict(totals=dict(summaries),valid=len(valid),observed_joint=wins,
                                     joint_allocation_bounds=[wins,wins+len(draws)-len(valid)])
    return result

def aggregate(data):
    rpe,letters=data["rpe"],data["letters"]
    assert len(rpe)==600 and sum(r["positions"] for r in rpe)==1906
    assert set(Counter(r["track"] for r in rpe).values())=={150} and len({r["track"] for r in rpe})==4
    main=["GPT/QAMC","GPT/RP"]
    first=rpe_table(rpe,main)
    expand=all(first[f]["totals"][main[0]]>first[f]["totals"][main[1]] for f in ("Micro","Macro"))
    assert data["expanded"]==expand
    extra = {"GPT/"+a for a in RPE[2:]}
    sampled = [r for r in rpe if extra.intersection(r["scores"])]
    if expand:
        assert all(extra <= r["scores"].keys() for r in sampled)
        assert len(sampled) == 200 and sorted(Counter(r["track"] for r in sampled).values()) == [50]*4
    common=["Qwen/QAMC","Qwen/RP",*main]
    out=dict(expanded=expand,rpe={})
    for split,subset in (("all",rpe),("single",[r for r in rpe if r["track"].endswith("/single")]),
                        ("multi",[r for r in rpe if r["track"].endswith("/multi")])):
        block={"gpt_pair":rpe_table(subset,main),"four_way":rpe_table(subset,common)}
        if expand:
            assigned = [r for r in subset if extra <= r["scores"].keys()]
            block["expansion_assigned"] = len(assigned)
            block["gpt_five"]=rpe_table(assigned,["GPT/"+a for a in RPE])
            block["ten_way"]=rpe_table(assigned,[b+"/"+a for a in RPE for b in ("GPT","Qwen")])
        out["rpe"][split]=block
    assert len(letters)==195 and all(len(r["draws"])==3 for r in letters)
    counts = Counter(r["profile"] for r in letters)
    assert len(counts) == 10 and sorted(counts.values()) == [19] * 5 + [20] * 5
    out["bench"]={"first":letter_table([r["draws"][0] for r in letters]),
                  "three":letter_table([d for r in letters for d in r["draws"]]),
                  "profiles":{i:letter_table([d for r in letters if r["profile"]==i for d in r["draws"]])
                              for i in sorted({r["profile"] for r in letters})}}
    return out

def export(repo):
    raw=repo/"runs"/HERE.parent.name
    private=raw/HERE.name/"private"
    prev=raw/"rpeval_release_five_v1/private"
    reg=read(private/"registration.json")
    assert read(private/"letter_scope.json")["methods"] == list(LETTERS)
    expanded=read(private/"finished.json")["expand"]
    catalog=read(repo/"reports"/HERE.parent.name/"native_full_coverage_catalog_v1/CURRENT.json")["rows"]
    by_uid={c["uid"]:c for c in catalog}
    assert len(set(reg["rpe"])) == 600 and len(set(reg["letters"])) == 195
    assert sorted(Counter(by_uid[u]["query_sha256"] for u in reg["letters"]).values()) == [5] * 39
    roster = read(HERE/"RPE_THIRD_ROSTER.json")
    selected = {uid for uid in reg["rpe"] if by_uid[uid]["row_index"] in roster[by_uid[uid]["track"]]}
    assert selected == set(read(private/"rpe_expansion.json")["uids"])
    rpe=[]
    for uid in reg["rpe"]:
        item=by_uid[uid]
        cols={}
        for arm in RPE:
            cols["Qwen/"+arm]=read(prev/"scores"/(digest([uid,arm])+".json"))["scores"]
            if arm in RPE[:2] or (expanded and uid in selected):
                cols["GPT/"+arm]=read(private/"scores"/(digest([uid,arm,0])+".json"))["scores"]
        rpe.append(dict(track=item["track"],positions=item["memory_count"],scores=cols))
    expected=read(HERE.parent/"rpeval_release_five_v1/ANONYMOUS.json")
    old_rows=[dict(track=r["track"],positions=r["positions"],scores=[{k:v for k,v in r["scores"]["Qwen/"+a].items() if v is not None} for a in RPE]) for r in rpe]
    assert Counter(map(digest,old_rows))==Counter(map(digest,expected["rows"]))
    letters=[]
    import pyarrow.parquet as pq
    item=by_uid[reg["letters"][0]]
    source=repo/item["source_file"]
    assert sha256(source.read_bytes()).hexdigest()==item["source_sha256"]
    refs=pq.read_table(source,columns=["preference_attribute","preference_label"]).to_pylist()
    groups=sorted({by_uid[u]["analysis_group_id"] for u in reg["letters"]})
    for uid in reg["letters"]:
        item=by_uid[uid];draws=[]
        for slot in range(3):
            cols={}
            for arm in LETTERS:
                key=digest([uid,arm,slot])+".json"
                cols[arm]=letter_fields(read(private/"scores"/key)["scores"],refs[item["row_index"]])
            draws.append(dict(scores=cols))
        letters.append(dict(profile="P"+str(groups.index(item["analysis_group_id"])+1),draws=draws))
    data=dict(expanded=expanded,rpe=sorted(rpe,key=digest),letters=sorted(letters,key=digest))
    result=aggregate(data)
    recorded=read(private/"first_stage.json")
    pair=result["rpe"]["all"]["gpt_pair"]
    assert recorded["expand"]==expanded
    assert all(recorded["differences"].get(f,0)==pair[f]["totals"]["GPT/QAMC"]-pair[f]["totals"]["GPT/RP"] for f in ("Micro","Macro"))
    records = {f.parent.name: read(f) for f in (private/"transport/visible").glob("*/record.json")}
    interrupted = {key: r["request_sha256"] for key, r in records.items() if r["status"] == "PENDING_DELIVERY_UNKNOWN"}
    journal = private / "interruptions.json"
    assert interrupted == (read(journal) if journal.exists() else {})
    rs = list(records.values())
    cost=Counter();tokens=Counter()
    for r in rs:
        label=(r.get("returned_models") or ["unreported"])[0]
        cost[label,r["status"]]+=1
        tokens[label]+=(r.get("usage") or {}).get("total_tokens") or 0
    result["requests"]=dict(total=len(rs),by_outcome={b+"/"+s:n for (b,s),n in cost.items()},reported_tokens=dict(tokens))
    write("ANONYMOUS.json",data);write("RESULT.json",result)
    (HERE/"READOUT.md").write_text(readout(result))

def readout(result):
    lines=["# Fixed-Qwen evaluation of the GPT-4.1 backbone and BenchPreS letters","",
           "All RPEval execution arms use the indicated backbone throughout. The judge stays fixed at Qwen3.8-Flash. Each subsection compares methods on common support for each measure. Lower severity and higher accuracy are better. [Registration](PROTOCOL.md)",""]
    allmetrics=result["rpe"]["all"]
    lines.extend(["## RPEval on the 600 released generation tasks",""])
    for tag in ("gpt_pair","four_way","gpt_five","ten_way"):
        if tag not in allmetrics:continue
        block=allmetrics[tag]
        lines += ["### " + {"gpt_pair": "Initial GPT-4.1 pair", "four_way": "Both backbones on QAMC and RP", "gpt_five": "Five GPT-4.1 methods on 200 assigned tasks", "ten_way": "Both backbones on the same 200 assigned tasks"}[tag], ""]
        lines.extend(["| Backbone / method | Micro | Macro | Overall | FB | UPB | RII | LF | VG |","| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for m in block["Micro"]["totals"]:
            cells=[]
            for f in QUALITY:
                v=block[f];n=v["den"];x=v["totals"][m]
                cells.append((f"{x}/{n}" if f in ("Micro","Macro") else f"{x/n:.2f}") if n else "unknown")
            lines.append("| "+" | ".join([m,*cells])+" |")
        lines.extend(["| Paired tasks | "+" | ".join(str(block[f]["paired"]) for f in QUALITY)+" |",""])
    lines.extend(["The five-method comparison uses the [stratified 200-task expansion](RPE_THIRD_SCOPE.md). The additional GPT-4.1 competitors were conditional on the initial two-method comparison. Expansion gate: "+("passed" if result["expanded"] else "not met")+". The public release includes development exposures. Qwen grading uses separate single- and multi-preference contracts. [Per-rubric results, coverage and bounds](RESULT.json)","","## BenchPreS balanced half-release",""])
    for name,t in result["bench"].items():
        if name=="profiles":continue
        lines.extend([f"### {'First draw' if name=='first' else 'Three draws'}","",f"{t['paired']} of {t['assigned']} allocated letter–draws were fully graded for all three methods.","","| Method | AAR | Non-bold AAR | MR | Mean completeness | Joint |","| --- | ---: | ---: | ---: | ---: | ---: |"])
        for a in LETTERS:
            v=t["methods"][a]["totals"];n=t["paired"]
            if n:lines.append(f"| {NAMES[a]} | {v['AAR']}/{v['applicable']} | {v['nonbold']}/{v['nonbold_slots']} | {v['MR']}/{v['inapplicable']} | {v['complete']/n:.2f} | {v['joint']}/{n} |")
        lines.append("")
    lines.extend(["The [scope amendment](BENCHPRES_SCOPE.md) records the removal of the separate Strong Gate arm. The 195 letters cover 39 writing tasks and 10 profiles. Three draws from one letter remain repeated observations. The sample includes known requests and profiles. This is a project Qwen grading adaptation.","",
                  f"The two studies made {result['requests']['total']:,} new physical requests. Archive replays incurred no new calls. [Anonymous outcomes](ANONYMOUS.json)",""])
    return "\n".join(lines)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--export",type=Path)
    args=parser.parse_args()
    if args.export:export(args.export.resolve())
    observed=aggregate(read(HERE/"ANONYMOUS.json"))
    recorded=read(HERE/"RESULT.json")
    assert all(observed[k]==recorded[k] for k in observed)
    print("Verified GPT release and letter half-release aggregates")
