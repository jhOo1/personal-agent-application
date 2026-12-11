"""Export and verify the paired, score-only recovery ledger independently of the first pass."""
from collections import Counter
from pathlib import Path
import argparse
import json

import settle as original

HERE=original.HERE
ARMS=original.ARMS

def export(root):
    base=root/"runs"/HERE.parent.name
    first=base/HERE.name/"private"
    second=base/(HERE.name+"_recovery")/"private"
    assert original.read(second/"finished.json")=={"assigned":1000,"tasks":200}
    ids=original.read(first/"registration.json")["uids"]
    rows=[]; actions=Counter()
    for u,previous in zip(ids,original.read(HERE/"ANONYMOUS.json"),strict=True):
        row = dict(track=previous["track"],row_index=previous["row_index"],positions=previous["positions"],scores={},status={})
        for a in ARMS:
            key=original.digest([u,a,0])+".json"
            before=original.read(first/"answers"/key)
            after=original.read(second/"answers"/key)
            old=original.read(first/"scores"/key)
            new=original.read(second/"scores"/key)
            if before["status"]=="OK":
                assert after==before
            if old["scores"] or old["status"]=="GRADED":
                assert new==old
            assert previous["scores"]["MiniMax/"+a]==old["scores"]
            row["scores"][a]=new["scores"]
            row["status"][a]=new["status"]
            events=original.read(second/"traces"/key)
            for stage,event,h in events:
                actions[(stage,event)]+=1
            if old["scores"] or old["status"]=="GRADED":
                assert not events
            if before["status"]=="OK":
                assert all(stage in {"DetailedJudge","Figure14Judge","JudgeField"} for stage,event,h in events)
        rows.append(row)
    transport=Counter(); tokens=Counter()
    for f in (second/"transport/visible").glob("*/record.json"):
        r=original.read(f)
        wire=original.read(f.with_name("request.json"))
        transport[wire["model"],r["status"],r.get("error") or "-"]+=1
        if r["status"]=="OK":
            tokens[wire["model"]]+=(r.get("usage") or {}).get("total_tokens") or 0
    return {"rows":rows,"events":[[*k,n] for k,n in sorted(actions.items())],
            "physical_attempts":[[*k,n] for k,n in sorted(transport.items())],"reported_tokens":dict(tokens)}

def summarize(data):
    prev=original.read(HERE/"ANONYMOUS.json")
    old=original.read(HERE/"RESULT.json")
    merged=[]
    assert len(data["rows"])==len(prev)==200
    for r,o in zip(data["rows"],prev,strict=True):
        assert all(r[k]==o[k] for k in ("row_index","track","positions"))
        assert set(r["scores"])==set(r["status"])==set(ARMS)
        for a in ARMS:
            if o["scores"]["MiniMax/"+a]:
                assert r["scores"][a]==o["scores"]["MiniMax/"+a]
        merged.append({**o,"scores":{**o["scores"],**{"MiniMax/"+a:v for a,v in r["scores"].items()}},"status":r["status"]})
    result=original.aggregate(merged)
    lines = ["# MiniMax-M2.5 RPEval follow-up", "",
             "The recovery keeps all initial successful answers and grades. It can make additional calls after explicitly empty server errors or after malformed intermediate output. The schema reminders change the execution contract, so this result is reported separately from the first pass. All reported accuracy uses the same Qwen judge.", "",
             "| Method | Initial Micro coverage | After recovery | Newly scorable |", "|---|---:|---:|---:|"]
    for a in ARMS:
        x,y=[p["minimax"]["Micro"]["coverage"]["MiniMax/"+a]["tasks"] for p in (old,result)]
        lines.append(f"| {original.NAMES[a]} | {x}/200 | {y}/200 | {y-x} |")
    lines+=["",f"Five-method common Micro coverage: {old['minimax']['Micro']['paired']}/200 initially and {result['minimax']['Micro']['paired']}/200 after recovery. These two samples can contain different tasks.", "",
            "## Recovery request accounting","", "| Execution / grading model | Physical attempts | Returned OK | Reported tokens from OK receipts |", "|---|---:|---:|---:|"]
    for model in sorted({r[0] for r in data["physical_attempts"]}):
        count=sum(n for m,_,_,n in data["physical_attempts"] if m==model)
        ok=sum(n for m,s,_,n in data["physical_attempts"] if m==model and s=="OK")
        lines.append(f"| {model} | {count} | {ok} | {data['reported_tokens'].get(model,0)} |")
    lines+=["","The complete metric tables below describe the recovery series. The cross-backbone panel reuses original Qwen and GPT-4.1 scores; the additional recovery budget applies only to MiniMax.","",
            "## MiniMax execution" + original.report(result).split("## MiniMax execution",1)[1].split("[Protocol]",1)[0].rstrip(),
            "", "[Original results](READOUT.md) · [Recovery protocol](RECOVERY.md) · [Anonymous recovery ledger](RECOVERY_SCORES.json) · [First-pass receipt audit](TRANSPORT_AUDIT.json) · [All recovered metrics and bounds](RECOVERY_RESULTS.json)",""]
    return result,"\n".join(lines)

def save(name,body,write):
    p=HERE/name
    if write and not p.exists():p.write_text(body)
    assert p.read_text()==body,name

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--export", type=Path)
    args=parser.parse_args()
    data=export(args.export.resolve()) if args.export else original.read(HERE/"RECOVERY_SCORES.json")
    result,report=summarize(data)
    for name,item in (("RECOVERY_SCORES.json",data),("RECOVERY_RESULTS.json",result)):
        save(name,json.dumps(item,sort_keys=True,indent=2)+"\n",args.export)
    save("RECOVERY_RESULTS.md",report,args.export)
    print(report)
