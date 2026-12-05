"""Judge fixed answers with a same-task sibling history or just its matched donor record."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import random
import sys
from reviewer_history_control import prepare, read, sha, vote, review


def run(root, prep, mode):
    home, keys = prepare(root,prep)
    wires=read(prep)
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    new=root/"reviewer_sibling_history_v1"
    old=root/"agreed_one_reviewer_history_control_v1"
    jobs={}
    variants={}
    groups=set()
    for uid, arms in wires.items():
        c=cards[uid]
        history=[s["text"] for s in c["sources"]]
        selected,=json.loads(arms["LOCAL"]["messages"][1]["content"].split("<Personas>\n")[1].split("\n<Question>")[0])
        slot,=[i for i,v in enumerate(history) if v==selected]
        options=[]
        for other in cards.values():
            if other["domain"]!="RPEval" or other["task"]!=c["task"]: continue
            donor=[s["text"] for s in other["sources"]]
            if len(donor)!=len(history) or selected in donor or donor[slot] in history:continue
            options.append(donor)
        if not options:continue
        donor=min(options,key=lambda h:sha(["same-query-sibling-v1",uid,h]))
        patched=list(history)
        patched[slot]=donor[slot]
        variants[uid]={"home":history,"masked":[],"single_swap":patched,"sibling":donor}
        groups.add(c["group"])
        for first in ("LOCAL","EMPTY"):
            original=home[keys[uid,first]]
            for hist in (patched,donor):
                pair={**original,"history":hist}
                jobs[sha(pair)]=pair
    assert len(variants)<=25
    if mode=="count":return dict(tasks=len(variants),groups=len(groups),wires=len(jobs))
    reused={k for k in jobs if (old/k/"receipt.json").is_file()}
    if mode=="run":
        new.mkdir(mode=0o700,exist_ok=False)
        order=sorted(jobs.keys()-reused);random.Random(82211).shuffle(order)
        with ThreadPoolExecutor(6) as pool:list(pool.map(lambda k: review(jobs[k],new/k),order))
        return
    histograms=defaultdict(Counter)
    transitions=defaultdict(Counter)
    common=Counter()
    for uid,histories in variants.items():
        states={}
        for cond,hist in histories.items():
            orders=[]
            for first,last in (("LOCAL","EMPTY"),("EMPTY","LOCAL")):
                pair={**home[keys[uid,first]],"history":hist}
                k=sha(pair)
                directory=old if cond in ("home","masked") or k in reused else new
                raw=vote(directory,k,pair)
                orders.append({"X":first,"Y":last}.get(raw,raw))
            states[cond]="missing" if "missing" in orders else orders[0] if orders[0]==orders[1] else "unresolved"
            histograms[cond][states[cond]]+=1
        for cond in ("single_swap","sibling","masked"):
            transitions[cond][states["home"]+"/"+states[cond]]+=1
        if all(v in ("LOCAL","EMPTY") for v in states.values()):
            common["/".join(states[k] for k in ("home","single_swap","sibling","masked"))]+=1
    receipts=[read(new/k/"receipt.json") for k in jobs.keys()-reused]
    return dict(tasks=len(variants),groups=len(groups),new_calls=len(receipts),reused_variants=len(reused),
                receipt_status=Counter(r["status"] for r in receipts),unknown_usage=sum(not r.get("usage") for r in receipts),
                stable=histograms,from_home=transitions,common_four=common)


if __name__=="__main__":
    assert sys.argv[3] in ("count","run","report")
    result=run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
    if result is not None:print(json.dumps(result,sort_keys=True,indent=2))
