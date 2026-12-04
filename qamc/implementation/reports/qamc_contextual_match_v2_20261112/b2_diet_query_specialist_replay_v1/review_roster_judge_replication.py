"""Test the home-history prerequisite of shared-answer claims on the masked review roster."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import json
from full_pass_judge_overlap import arm_bounds


def read(path):
    return json.loads(path.read_bytes())


def check(root, key):
    families = defaultdict(list)
    for row in read(key):
        families[row["family"]].append(row)
    cards = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    dev = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    qwen, gpt = [read(root/run/"private/SETTLED.json") for run in
                 ("qamc_p_fixed_writer_qwen_grading_v1","qamc_p_fixed_writer_history_v1_independent")]
    counts = Counter()
    groups = set()
    for cells in families.values():
        home, = {r["original_uid"] for r in cells}
        away, = {r["history_uid"] for r in cells if r["history_uid"] != home}
        assert len(cells)==4 and {(r["arm"],r["history_uid"]) for r in cells}==set(product(("KEEP","EMPTY"),(home,away)))
        assert dev[home]["partition"]==dev[away]["partition"]=="development"
        assert dev[home]["task"]==dev[away]["task"] and dev[home]["stratum"]=="contains_C" and dev[away]["stratum"]=="all_A"
        groups.add(dev[home]["group"])
        states=[]
        for results in (qwen,gpt):
            assert home in results["writers"]
            for lo,hi in arm_bounds(results,home,cards[home]["positions"]):
                states.append("pass" if lo else "fail" if hi==0 else "unknown")
        counts["/".join(states)]+=1
    assert len(groups)==len(families)==24
    return {"families":len(families),"home_Qwen_KEEP_EMPTY_then_GPT41_KEEP_EMPTY":dict(sorted(counts.items()))}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run_root",type=Path)
    p.add_argument("coordinator_key",type=Path)
    a=p.parse_args()
    print(json.dumps(check(a.run_root,a.coordinator_key),indent=2))
