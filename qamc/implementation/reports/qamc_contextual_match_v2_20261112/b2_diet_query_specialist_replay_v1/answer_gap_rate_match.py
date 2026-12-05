"""Enumerate outcome-blind switches at the observed rates within RP-predicted roles."""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from runpy import run_path

from shared_rp_policy import HERE, bucket
from batch_draw_identity import ROOT, read
from shared_draw_scores import assigned_rows, outcome


def compare(strata, actual):
    """All subsets within each stratum have the same probability."""
    histograms = []
    for ids in strata.values():
        k = sum(u in actual for u,_ in ids)
        counts = Counter()
        for subset in combinations([delta for _,delta in ids],k):
            counts[tuple(sum(row[i] for row in subset) for i in range(3))] += 1
        histograms.append(counts)
    joint = Counter()
    for terms in product(*(h.items() for h in histograms)):
        values, weights = zip(*terms)
        mass = 1
        for weight in weights:
            mass *= weight
        joint[tuple(map(sum,zip(*values)))] += mass
    observed = tuple(sum(d[i] for ids in strata.values() for u,d in ids if u in actual) for i in range(3))
    assert observed in joint
    total = sum(joint.values())
    return dict(assignments=total, observed_delta=observed,
                mean_delta=[sum(m*v[i] for v,m in joint.items())/total for i in range(3)],
                equal_or_better_both_match=sum(m for v,m in joint.items() if all(v[i]>=observed[i] for i in (0,1))),
                better_both_match=sum(m for v,m in joint.items() if all(v[i]>observed[i] for i in (0,1))))


def run():
    choices = {(u,a):v for u,a,v in read(ROOT/"answer_gap_switch_v1/private/CHOICES.json")}
    roster = {u for u,_ in choices}
    rp = run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](roster)
    strata = defaultdict(list)
    ordered = sorted(assigned_rows(),key=lambda r:(r["family"],r["inputs"],r["stratum"]))
    for s,r in zip(ordered,read(HERE/"QWEN_WRITER_CORRECTION.json")["rows"],strict=True):
        uid=s["uid"]
        if uid not in roster:
            continue
        assert (s["family"],s["inputs"],s["stratum"])==(r["task"],r["task_history"],r["stratum"])
        assert s["empty"]==r["scores"]["empty"] and s["rp"]==r["scores"]["rp"]
        delta=tuple(b-a for a,b in zip(s["empty"],s["rp"],strict=True))
        strict=int(outcome(r,"rp")=="pass")-int(outcome(r,"empty")=="pass")
        strata[bucket(rp[uid])].append((uid,(*delta,strict)))
    sets={arm:{u for u in roster if choices[u,arm]=="SWITCH"} for arm in ("GENERAL","GAP")}
    assert sum(map(len,strata.values()))==len(roster)==20
    result={arm:compare(strata,switched) for arm,switched in sets.items()}
    result["shared_switches"]=len(sets["GENERAL"] & sets["GAP"])
    if sets["GAP"] <= sets["GENERAL"]:
        ordinary_switches = {role:[row for row in ids if row[0] in sets["GENERAL"]] for role,ids in strata.items()}
        result["thin_general_to_gap"] = compare(ordinary_switches,sets["GAP"])
    return result


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
