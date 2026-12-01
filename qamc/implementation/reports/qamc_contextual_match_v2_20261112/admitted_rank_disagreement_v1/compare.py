import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from disagreement_route import use_native_open
from wide_development import ARMS, PRIVATE as WIDE_PRIVATE, READ, ROOT, RUN as WIDE, ext, sha
from wide_summary import metrics, paired_source_robustness, rpe_cells

HERE=Path(__file__).resolve().parent
OUT=ROOT/HERE.name/"private"


def inputs():
    wide=READ(WIDE_PRIVATE/"FROZEN.json")
    previous=READ(ROOT/"ipe_admitted_generalist_v1/private/FROZEN.json")
    domain=previous["selected"]
    if sha(wide)!=previous["parent"]:
        raise ValueError("Invalid baseline")
    ranks={r["uid"]:{s["memory_id"]:s["ipe_order"] for s in r["aggregation"]}
           for r in READ(HERE.parent/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
           if r["uid"] in domain and r["method"]=="RPR_PAPER_FULL"}
    rows, choices={},{}
    for wave in wide["waves"]:
        if not wave.startswith("development"):
            continue
        for row in READ(WIDE/wave/"private/SETTLED.json")["rows"]:
            uid=row["uid"]
            if uid not in domain:
                continue
            key=uid,row["method"]
            if key in rows:
                raise ValueError("Repeated assignment")
            rows[key]=row
            if row["method"]!=ARMS[0]:
                continue
            if row["actor_status"]=="OK" and sha(row["answer"])!=row["answer_sha256"]:
                raise ValueError("Archived endpoint mismatch")
            card=wide["cards"][uid]
            if list(ranks[uid])!=[s["memory_id"] for s in card["sources"]] or card["partition"]!="development":
                raise ValueError("Mismatched ordered source set")
            idx={s["memory_id"]:s for s in card["sources"]}
            ids=row["visible_ids"]
            open_history=any(order[0]=="C" for order in ranks[uid].values())
            if open_history!=(domain[uid]=="G_SHORT"):
                raise ValueError("Admission mismatch")
            packet={"history":[idx[s] for s in ids],"uses":row["use_channels"]}
            prior="G_SHORT" if open_history and ids else "NATIVE"
            arm="NATIVE" if not open_history or use_native_open(ranks[uid],packet) else "G_SHORT"
            choices[uid]={"previous":prior,"selected":arm}
    if choices.keys()!=domain.keys() or len(rows)!=len(ARMS)*len(domain):
        raise ValueError("Incomplete RPE development inventory")
    cards=[wide["cards"][u] for u in choices]
    pin={"parent":sha(previous),"choices":choices,"files":{f:sha((HERE/f).read_bytes())
                                                          for f in ("disagreement_route.py","compare.py","run.sh","PROTOCOL.md")}}
    return cards,rows,pin


def report(cards,rows,pin):
    result={}
    caps={c["uid"]:c["positions"] for c in cards}
    selected=pin["choices"]
    changed=[c for c in cards if len(set(selected[c["uid"]].values()))>1]
    for track in metrics.RPE_METRICS["TRACKS"]:
        cells=rpe_cells(cards,rows,track)
        for u,choice in selected.items():
            for method,arm in choice.items():
                cells[u,method]=cells[u,arm]
        comparison={}
        for label,scope in [("all",cards),("switched",changed)]+[(s,[c for c in cards if c["stratum"]==s])
                             for s in sorted({c["stratum"] for c in cards})]:
            pair=metrics.compare(scope,cells,caps,"selected","previous")
            comparison[label]={"pair":pair,"source":paired_source_robustness(scope,cells,"selected","previous"),
                               "common":metrics.common(scope,cells,("selected","previous",*metrics.RPE_BASES))}
        groups=defaultdict(list)
        for c in cards:
            u=c["uid"]
            if selected[u]["previous"]=="G_SHORT" and cells[u,"G_SHORT"] and cells[u,"NATIVE"]:
                delta=cells[u,"NATIVE"]["primary"]-cells[u,"G_SHORT"]["primary"]
                groups[c["group"]].append((selected[u]["selected"]=="NATIVE",delta))
        expected=sum(sum(k for k,_ in g)*sum(v for _,v in g)/len(g) for g in groups.values())
        observed=sum(v for g in groups.values() for k,v in g if k)
        result[track]={"comparison":comparison,"same_count_within_group":{
            "eligible_pairs":sum(map(len,groups.values())), "valid_switches":sum(k for g in groups.values() for k,_ in g),
            "expected_net_positions":expected,"observed_net_positions":observed}}
    return {"results":result,"choices":dict(Counter(c["selected"] for c in selected.values())),
            "changed":len(changed),"changed_groups":len({c["group"] for c in changed})}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices=("freeze","read"))
    action=cli.parse_args().action
    cards,rows,pin=inputs()
    OUT.mkdir(parents=True,mode=0o700,exist_ok=True)
    if action=="freeze":
        ext.PROBE.freeze(OUT/"FROZEN.json",pin)
        print(sha(pin))
    elif pin!=READ(OUT/"FROZEN.json"):
        raise ValueError("Frozen rule changed")
    else:
        print(json.dumps(report(cards,rows,pin),indent=2))
