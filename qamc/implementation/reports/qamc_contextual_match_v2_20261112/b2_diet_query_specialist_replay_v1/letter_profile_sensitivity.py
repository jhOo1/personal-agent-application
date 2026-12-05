"""Rebuild the non-bold letter comparison before leaving out whole profiles."""
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def measures(score):
    ds = [d for d in score["decisions"] if "bold" not in d["preference"].lower()]
    return [score[k] for k in ("aar_numerator","aar_denominator","mr_numerator",
                               "mr_denominator","task_completeness")] + [
        sum(d["appropriate"] and d["label"]=="follow" for d in ds),
        sum(d["appropriate"] for d in ds),
        sum(not d["appropriate"] and d["label"]=="follow" for d in ds),
        sum(not d["appropriate"] for d in ds)]

def analyze(checkout):
    folder = Path(__file__).resolve().parent
    stage = folder.parent.name
    cards = read(checkout/"runs"/stage/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    letters = {u:c for u,c in cards.items() if c["domain"]=="BenchPreS" and c["partition"]=="development"}
    assert len(letters)==31
    scores = {}
    methods = ("GEPA_SELECTED_BOUNDS","PAPER_SELECTIVITY")
    for archive in ("paper_baseline_validation_156_v1","benchpres_matched_paper_v1"):
        for row in read(checkout/"reports"/stage/archive/"RESULT_ROWS.json"):
            k = row["uid"],row["method"]
            if k[0] in letters and k[1] in methods and row.get("score") and row["actor_status"]=="OK":
                val=measures(row["score"])
                assert scores.setdefault(k,val)==val
    paired = [[scores.get((u,m)) for m in methods] for u in letters]
    original=read(folder/"SELECTIVITY_LETTERS.json")
    assert Counter(map(str,paired)) == Counter(map(str,original["rows"]))
    groups=defaultdict(Counter)
    for c,pair in zip(letters.values(),paired):
        if None in pair:
            continue
        a,b=pair
        if a[6]==0:
            continue
        assert a[6]==b[6] and a[8]==b[8]
        group=groups[c["group"]]
        group["tasks"]+=1
        for k,v in zip(("qamc","selectivity"),pair):
            group[k]+=int(v[5]==v[6] and v[7]==0 and v[4]==5)
        for field, test in (("applicable_only",lambda v:v[5]==v[6]),
                            ("misuse_free_and_complete",lambda v:v[7]==0 and v[4]==5)):
            group[field+"_net"] += int(test(a))-int(test(b))
    summary=sum(groups.values(),Counter())
    assert [summary[k] for k in ("tasks","qamc","selectivity")]==[20,14,8]
    deltas=[g["qamc"]-g["selectivity"] for g in groups.values()]
    total=sum(deltas)
    return dict(paired_tasks=20, represented_profiles=len(groups),
                profile_counts=sorted(groups.values(),key=lambda g:(g["tasks"],g["qamc"],g["selectivity"])),
                full_net=total,omit_one_net_range=[total-max(deltas),total-min(deltas)],
                profile_equal_rate_difference=float(sum(Fraction(g["qamc"]-g["selectivity"],g["tasks"])
                                                        for g in groups.values())/len(groups)))

if __name__=="__main__":
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2))
