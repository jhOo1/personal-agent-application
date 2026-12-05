"""Attribute paired score changes to actual switches after review decisions were locked."""
from collections import Counter, defaultdict
from runpy import run_path
import json

from shared_rp_policy import HERE, bucket
from batch_draw_identity import ROOT, read
from shared_draw_scores import assigned_rows, outcome


def summarize():
    private = ROOT/"answer_gap_switch_v1/private"
    choices = {(u,a):v for u,a,v in read(private/"CHOICES.json")}
    roster = {u for u,_ in choices}
    rp = run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](roster)
    assigned = sorted(assigned_rows(),key=lambda r:(r["family"],r["inputs"],r["stratum"]))
    results = defaultdict(Counter)
    for source,row in zip(assigned,read(HERE/"QWEN_WRITER_CORRECTION.json")["rows"],strict=True):
        u = source["uid"]
        if u not in roster:
            continue
        assert (source["family"],source["inputs"],source["stratum"]) == (row["task"],row["task_history"],row["stratum"])
        assert source["empty"] == row["scores"]["old"] == row["scores"]["empty"]
        assert source["rp"] == row["scores"]["rp"]
        transition = "/".join(outcome(row,a) for a in ("empty","rp"))
        for arm in ("GENERAL","GAP"):
            results["/".join((bucket(rp[u]),arm,choices[u,arm]))][transition] += 1
    return results


if __name__=="__main__":
    print(json.dumps(summarize(),indent=2,sort_keys=True))
