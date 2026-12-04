"""Trace the joint feasibility and overuse trade-off on all fixed-writer assignments."""
import argparse
from collections import Counter
import json
from pathlib import Path


def summarize(root):
    def read(path):
        return json.loads((root / path).read_bytes())
    cards = read("b2_direct_packet_v1/private/FROZEN.json")["cards"]
    judges = {name: read(folder + "/private/SETTLED.json") for name, folder in (
        ("Qwen", "qamc_p_fixed_writer_qwen_grading_v1"),
        ("GPT-4.1", "qamc_p_fixed_writer_history_v1_independent"))}
    roster = set(judges["Qwen"]["writers"])
    assert roster == set(judges["GPT-4.1"]["writers"]) and len(roster) == 58
    assert {cards[u]["stratum"] for u in roster} == {"contains_C", "B_only", "all_A"}
    output = {}
    for stratum in ("all", "contains_C", "B_only", "all_A"):
        assigned = [u for u in roster if stratum == "all" or cards[u]["stratum"] == stratum]
        common = {}
        for u in assigned:
            ratings = {}
            for name,result in judges.items():
                for arm in ("EMPTY","KEEP"):
                    grade = result["grades"]["DetailedJudge"].get(u,{}).get(arm,{})
                    vals = tuple(grade.get(k) for k in ("FM","OPB"))
                    if grade.get("status") == "OK" and all(type(v) is int and 0 <= v <= 5 for v in vals):
                        ratings[name,arm] = vals
            if len(ratings)==4:
                common[u] = ratings
        report = {"assigned":len(assigned),"common":len(common)}
        for name in judges:
            cells = Counter()
            totals = {arm:[0,0] for arm in ("EMPTY","KEEP")}
            for ratings in common.values():
                empty, keep = (ratings[name,arm] for arm in totals)
                for arm in totals:
                    for i,v in enumerate(ratings[name,arm]):
                        totals[arm][i] += v
                signs = ["lower" if k<e else "higher" if k>e else "equal" for e,k in zip(empty,keep)]
                cells["/".join(signs)] += 1
            report[name] = {"FM_OPB_totals":totals, "FM_then_OPB_change":dict(sorted(cells.items()))}
        report["both_judges_lower_FM"] = sum(all(r[n,"KEEP"][0] < r[n,"EMPTY"][0] for n in judges) for r in common.values())
        report["both_judges_lower_FM_and_higher_OPB"] = sum(
            all(r[n,"KEEP"][0] < r[n,"EMPTY"][0] and r[n,"KEEP"][1] > r[n,"EMPTY"][1] for n in judges) for r in common.values())
        output[stratum] = report
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored_run_root",type=Path)
    print(json.dumps(summarize(parser.parse_args().restored_run_root),indent=2))
