"""Sharp bounds on author-B Match given only the original per-answer Match totals."""
import json
import re
import sys
from collections import Counter
from pathlib import Path


def read(p):
    return json.loads(p.read_bytes())


def main(root):
    here = Path(__file__).resolve().parent.parent
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    review = {k["original_uid"] for k in read(root/"support_cross_history_review_v1/original/coordinator_only.json")}
    rows = read(here/"b2_diet_query_specialist_replay_v1/ANCHOR_DEVELOPMENT_ROWS.json")
    index = {(row["task"],row["task_history"]):row for row in rows}
    families, variants, counts = {}, {}, {}
    for uid,c in sorted(cards.items()):
        if c["domain"]!="RPEval":
            continue
        t=json.dumps(c["task"],sort_keys=True)
        v=json.dumps([c["task"],c["sources"]],sort_keys=True)
        row=index[families.setdefault(t,len(families)+1),variants.setdefault(v,len(variants)+1)]
        labels=re.search(r"【intent】[：:]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
        n,k=len(labels),labels.count("B")
        assert n==row["positions"]
        if not k:
            continue
        for cohort in (["all_B_tasks","reviewed"] if uid in review else ["all_B_tasks"]):
            for i,track in enumerate(("Detailed","Figure14")):
                out=counts.setdefault(cohort+"/"+track,Counter())
                bounds={}
                for method in ("anchor","rp"):
                    score=row["scores"][method][i]
                    low,high=(0,k) if score is None else (max(0,score-(n-k)),min(k,score))
                    bounds[method]=(low,high)
                    out[method+"_min"]+=low
                    out[method+"_max"]+=high
                out["positions"]+=k
                out["tasks"]+=1
                out["delta_min"]+=bounds["anchor"][0]-bounds["rp"][1]
                out["delta_max"]+=bounds["anchor"][1]-bounds["rp"][0]
    assert counts["reviewed/Detailed"]["tasks"]==len(review)==14
    return counts


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,indent=2))
