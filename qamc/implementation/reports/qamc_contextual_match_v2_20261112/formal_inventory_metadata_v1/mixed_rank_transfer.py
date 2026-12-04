"""Check BCA vs BAC against offline labels within the same closed development task."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re
import sys


def evaluate(root):
    base = "qamc_contextual_match_v2_20261112"
    def read(path):
        return json.loads(path.read_bytes())
    run = root / "runs" / base
    cards = {u:c for u,c in read(run/"unified_development_panel_v1/private/FROZEN.json")["cards"].items()
             if c["domain"]=="RPEval" and c["partition"]=="development"}
    paths = read(run/"ipe_admitted_generalist_v1/private/FROZEN.json")["selected"]
    assert cards.keys()==paths.keys() and len(cards)==151
    tally = {rank:Counter() for rank in ("BAC","BCA")}
    mixed = Counter()
    tasks=Counter()
    seen=set()
    for row in read(root/"reports"/base/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json"):
        uid=row["uid"]
        if uid not in cards or row["method"]!="RPR_PAPER_FULL":
            continue
        assert uid not in seen
        seen.add(uid)
        card=cards[uid]
        orders=[x["ipe_order"] for x in row["aggregation"]]
        assert [x["memory_id"] for x in row["aggregation"]]==[s["memory_id"] for s in card["sources"]]
        assert (paths[uid]=="NATIVE")==all(s[0]!="C" for s in orders)
        if paths[uid]!="NATIVE":
            continue
        tasks["closed"]+=1
        text=card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels,=re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)",text)
        local={rank:Counter() for rank in tally}
        for order,label in zip(orders,labels,strict=True):
            if order in local:
                local[order][label]+=1
        for rank,hist in local.items():
            tally[rank].update(hist)
            tasks[rank]+=bool(hist)
        if all(local.values()):
            values=[Fraction(h["B"]+h["C"],h.total()) for h in (local["BCA"],local["BAC"])]
            delta=values[0]-values[1]
            mixed["higher" if delta>0 else "lower" if delta<0 else "equal"]+=1
    assert seen==cards.keys()
    return dict(eligible=len(cards),tasks=tasks,author_labels=tally,
                same_task_BCA_applicable_fraction_vs_BAC=mixed)


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
