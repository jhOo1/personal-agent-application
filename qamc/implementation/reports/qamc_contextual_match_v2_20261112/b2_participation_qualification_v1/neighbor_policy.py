"""Score frozen source-excluded program choice on archived development deliveries."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
import math
from pathlib import Path
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
METHODS = ("old", "rp", "memadapter")


def read(path):
    return json.loads(path.read_bytes())


def unit(vec):
    norm = math.sqrt(sum(v*v for v in vec.values()))
    return {k:v/norm for k,v in vec.items()} if norm else {}


def vector(text):
    chars = "".join(c for c in unicodedata.normalize("NFKC", text).lower() if c.isalnum())
    return unit(Counter(zip(chars, chars[1:])))


def cosine(a,b):
    if len(a)>len(b):
        a,b=b,a
    return sum(v*b.get(k,0) for k,v in a.items())


def features(card):
    fields = card["task"]
    task = vector(" ".join(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,sort_keys=True)
                           for _,v in sorted(fields.items())))
    history = Counter()
    for source in card["sources"]:
        history.update(vector(source["text"]))
    return task,unit(history)


def load_rows(root):
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    refs = read(HERE.parent/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    rows = read(HERE.parent/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
    development = [c for _,c in sorted(cards.items()) if c["domain"]=="RPEval"]
    ordinal = {id(card):i for i,card in enumerate(development)}
    original = list(zip(refs,development,strict=True))
    original.sort(key=lambda item:(item[0]["family"],item[0]["input_group"],item[0]["stratum"]))
    groups = {}
    for (ref,c),r in zip(original,rows,strict=True):
        group = groups.setdefault(c["group"],len(groups))
        assert (group,ref["family"],ref["input_group"],c["positions"],c["stratum"]) == (
            r["group"],r["task"],r["task_history"],r["positions"],r["stratum"])
        assert ref["scores"]["RPR_PAPER_FULL"]==r["scores"]["rp"]
        assert ref["scores"]["RELEASED_MEMADAPTER"]==r["scores"]["memadapter"]
        r["ordinal"]=ordinal[id(c)]
        r["features"]=features(c)
    assert len(rows)==151 and len(groups)==35
    return rows


def utility(row,method):
    return Fraction(sum(row["scores"][method])-sum(row["scores"]["old"]),2*row["positions"])


def choose(rows,bank,query,mode):
    by_source=defaultdict(list)
    for i in bank:
        ref=rows[i]
        s=cosine(query[0],ref["features"][0])
        if mode=="task_history":
            s=(s+cosine(query[1],ref["features"][1]))/2
        by_source[ref["group"]].append((s,-ref["ordinal"],i))
    if mode=="global":
        def value(m):
            return sum(sum(utility(rows[i],m) for _,_,i in refs)/len(refs) for refs in by_source.values())
    else:
        nearest=sorted((max(refs) for refs in by_source.values()),reverse=True)[:5]
        if not nearest or not nearest[0][0]>0:
            return "old"
        def value(m):
            return sum(utility(rows[i],m) for _,_,i in nearest)
    return max(METHODS,key=value)


def summary(rows,indices,choices):
    out=Counter()
    groups=defaultdict(lambda:[0,0])
    for i in indices:
        r,m=rows[i],choices[i]
        out["assigned"]+=1
        out["chose_"+m]+=1
        scores=r["scores"]
        if None in scores[m]+scores["old"]:
            out["unknown"]+=1
            continue
        out["positions"]+=r["positions"]
        out["double_perfect"]+=scores[m]==[r["positions"]]*2
        for t,name in enumerate(("detailed","figure14")):
            v=scores[m][t]
            out[name]+=v
            delta=v-scores["old"][t]
            out["delta_"+name]+=delta
            groups[r["group"]][t]+=delta
    return dict(counts=out,omit_best_group=[sum(v[t] for v in groups.values())-max(v[t] for v in groups.values()) for t in (0,1)])


def evaluate(root):
    rows=load_rows(root)
    all_ids=list(range(len(rows)))
    common=[i for i,r in enumerate(rows) if all(None not in r["scores"][m] for m in METHODS)]
    choices={k:[] for k in ("old","global","task_only","task_history")}
    for r in rows:
        bank=[i for i in common if rows[i]["group"]!=r["group"]]
        choices["old"].append("old")
        for mode in ("global","task_only","task_history"):
            choices[mode].append(choose(rows,bank,r["features"],mode))
    results={}
    for k,selection in choices.items():
        results[k]=dict(full=summary(rows,all_ids,selection),common=summary(rows,common,selection),
                        strata={s:summary(rows,[i for i in common if rows[i]["stratum"]==s],selection)
                                for s in sorted({r["stratum"] for r in rows})})
    ceilings={}
    for key in ("task","task_history","row"):
        cells=defaultdict(list)
        for i in common:
            cells[i if key=="row" else rows[i][key]].append(i)
        upper=[sum(max(sum(rows[i]["scores"][m][t] for i in ids) for m in METHODS)
                   for ids in cells.values()) for t in (0,1)]
        perfect=sum(max(sum(rows[i]["scores"][m]==[rows[i]["positions"]]*2 for i in ids)
                        for m in METHODS) for ids in cells.values())
        ceilings[key]=dict(cells=len(cells),track_specific_upper=upper,double_perfect_upper=perfect)
    return dict(common=len(common),assigned=len(rows),results=results,ceilings=ceilings)


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
