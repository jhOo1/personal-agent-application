"""Question-paired evaluation of fixed direct writers. No model access."""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import mean


def check(value, msg):
    if not value:
        raise ValueError(msg)


def digest(x):
    return sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def similarity(q,h):
    a,b=({s[i:i+2] for i in range(len(s)-1)} for s in (q,h))
    return Fraction(len(a&b),len(a|b))


def expected(block,k,values,gains):
    if not k:
        return 0.
    check(0<k<=len(block),"Invalid allocation")
    threshold=sorted((values[i] for i in block),reverse=True)[k-1]
    above=[i for i in block if values[i]>threshold]
    tied=[i for i in block if values[i]==threshold]
    return sum(gains[i] for i in above)+(k-len(above))*mean(gains[i] for i in tied)


def interval(diffs,scale=100):
    rand=Random(218001)
    values=sorted(scale*sum(rand.choices(diffs,k=len(diffs)))/(6*len(diffs)) for _ in range(10000))
    return dict(change=round(scale*sum(diffs)/(6*len(diffs)),5),ci=[round(values[i],5) for i in (250,9750)])


def length_check(rows):
    """Post hoc paired changes by question when length conflicts with role order."""
    out={}
    for key,eligible in (("shorter",lambda x,y:x<y),("equal",lambda x,y:x==y)):
        diffs=defaultdict(list)
        for q,chosen,change,n in rows:
            if chosen:
                for q2,other,alt,m in rows:
                    if q==q2 and not other and eligible(n,m):
                        diffs[q].append(change-alt)
        by_topic=[mean(values) for values in diffs.values()]
        out[key]=dict(pairs=sum(map(len,diffs.values())),questions=len(diffs),
                      wins=sum(x>0 for x in by_topic),losses=sum(x<0 for x in by_topic),
                      ties=sum(x==0 for x in by_topic))
    return out


def report(data,ledger):
    obs=ledger["rows"]
    check(ledger["source"]==digest(data) and set(obs)==set(data) and len(data)==216,"Wrong assignments")
    blocks=defaultdict(list)
    for key,(q,role,text,h) in data.items():
        check(obs[key]["order"] in (None,"ABC","ACB","BAC","BCA","CAB","CBA"),"Invalid order")
        blocks[q].append(key)
    check(len(blocks)==36 and all(len(b)==6 for b in blocks.values()),"Wrong cluster sizes")
    chosen={i for i,o in obs.items() if o["order"]=="BCA"}
    active={data[i][0] for i in chosen}
    mixed={data[i][0] for i,o in obs.items() if o["order"]=="BAC"} & active
    candidates={i for i,o in obs.items() if o["order"] in ("BCA","BAC") and data[i][0] in active}
    check({i for i,o in obs.items() if "scores" in o}==candidates,"Incomplete discordant candidates")
    check(sum(r["order"] is not None for r in obs.values())==187,"Different eligible population")
    for i in candidates:
        arms={"base","direct"}|({"verified"} if i in chosen else set())
        r=obs[i]
        check(set(r["answers"])==arms and set(r["scores"])=={"qwen","deepseek"},"Missing arms")
        for x in r["scores"].values():
            check(set(x)==arms and all(a["Macro"] in (0,1) and a["Micro"]==a["Macro"] and
                  0<=a["Judge"]<=5 and 0<=a["UPB"]<=5 for a in x.values()),"Invalid scores")
            for a in arms:
                for b in arms:
                    if r["answers"][a]==r["answers"][b]:
                        check(x[a]==x[b],"Different grades for shared response")
    result=dict(selected=len(chosen),questions=len(active),mixed=len(mixed),candidates=len(candidates),
                linked=sum(obs[i]["costs"]["has_link"] for i in chosen))
    result["expected_long_overlap"]=sum(expected(sorted(set(b)&candidates),len(set(b)&chosen),
        {i:len(data[i][3]) for i in b},{i:int(i in chosen) for i in b}) for b in blocks.values())
    for arm in ("direct","verified"):
        result[arm]={v:sum(obs[i]["costs"][arm].get(v,0) for i in chosen)
                     for v in ("attempts","responses","tokens")}
    features={"uniform":{i:0 for i in data},"similar":{i:similarity(*d[2:]) for i,d in data.items()},
              "long":{i:len(d[3]) for i,d in data.items()},"short":{i:-len(d[3]) for i,d in data.items()}}
    for j in ("qwen","deepseek"):
        scores={i:obs[i]["scores"][j] for i in candidates}
        changes={i:s["direct"]["Macro"]-s["base"]["Macro"] for i,s in scores.items()}
        out=result[j]={}
        out["length_check"]=length_check([(data[i][0],i in chosen,changes[i],len(data[i][3]))
                                          for i in candidates])
        for label,keys in (("rank",chosen),("alternative",candidates-chosen)):
            diffs=[changes[i] for i in keys]
            out[label]=dict(gains=diffs.count(1),losses=diffs.count(-1),net=sum(diffs))
        for feat,val in features.items():
            gap=[]
            for q in sorted(blocks):
                b=sorted(set(blocks[q])&candidates)
                k=len(set(b)&chosen)
                gap.append(sum(changes[i] for i in b if i in chosen)-expected(b,k,val,changes))
            out[feat]=dict(**interval(gap),net=round(out["rank"]["net"]-sum(gap),5),
                           wins=sum(v>1e-9 for v in gap),losses=sum(v< -1e-9 for v in gap))
        for field,scale in (("Macro",100),("UPB",1),("Judge",1)):
            gaps=[sum(scores[i]["direct"][field]-scores[i]["verified"][field]
                      for i in blocks[q] if i in chosen) for q in sorted(blocks)]
            out[field]=interval(gaps,scale)
            selected=[scores[i]["direct"][field]-scores[i]["verified"][field] for i in sorted(chosen)]
            if selected:
                out[field].update(selected_mean=round(mean(selected)*scale,5),
                                  greater=sum(x>0 for x in selected),lower=sum(x<0 for x in selected))
    result["rank_check"]=(len(mixed)>=10 and result["qwen"]["uniform"]["ci"][0]>0
                          and result["deepseek"]["uniform"]["change"]>0)
    result["replace"]=(result["rank_check"] and result["direct"]["responses"]<result["verified"]["responses"]
        and all(result[j]["Macro"]["ci"][0]>-1 and result[j]["Judge"]["ci"][1]<.05
                and result[j]["UPB"]["ci"][1]<.05 for j in ("qwen","deepseek")))
    return result


def older_controls(rows,features):
    """Post hoc controls on the earlier public-pool diagnostic."""
    check(len(rows)==len(features)==240,"Incomplete public panel")
    gains=[a-b if a is not None else 0 for q,s,b,a in rows]
    comparisons=length_check([(q,s,gains[i],features[i][0]) for i,(q,s,b,a) in enumerate(rows)
                              if s is not None])
    values={"similar":[Fraction(a,b) for n,a,b in features],
            "long":[n for n,a,b in features],"short":[-n for n,a,b in features]}
    result={}
    for name,priority in values.items():
        gaps=[]
        total=0.
        for qid in range(40):
            ids=[i for i,(q,s,_,_) in enumerate(rows) if q==qid and s is not None]
            selected=[i for i in ids if rows[i][1]]
            ref=expected(ids,len(selected),priority,gains)
            total+=ref
            gaps.append(sum(gains[i] for i in selected)-ref)
        result[name]=dict(**interval(gaps),net=round(total,5))
        if name=="long":
            hits=[int(r[1]==1) for r in rows]
            groups=[[i for i,(q,s,_,_) in enumerate(rows) if q==qid and s is not None] for qid in range(40)]
            result[name]["expected_overlap"]=round(sum(expected(b,sum(hits[i] for i in b),priority,hits)
                                                       for b in groups),5)
    result["length_check"]=comparisons
    return result


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    def read(name):
        return json.loads((root/(name+".json")).read_bytes())
    result=report(read("fresh_cases"),read("fresh_ledger"))
    result["earlier_controls"]=older_controls(read("selection"),read("selection_features"))
    print(json.dumps(result,indent=2))
