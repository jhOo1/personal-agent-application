"""Measure within-task score changes on the frozen panel's strict Qwen double failures."""
from collections import Counter
import argparse
import json
from pathlib import Path
from all_pair_transfer import verdict


def summarize(root, coordinator_key):
    def read(name):
        return json.loads((root / name).read_bytes())
    qwen = read("qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")
    gpt = read("qamc_p_fixed_writer_history_v1_independent/private/SETTLED.json")
    cards = read("figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    keys = json.loads(coordinator_key.read_bytes())
    homes = {k["original_uid"] for k in keys}
    assert len(homes) == len({cards[u]["group"] for u in homes}) == 24
    tracks = ("DetailedJudge", "Figure14Judge")
    def count(result, uid, arm, track):
        grade = result["grades"][track].get(uid, {}).get(arm, {})
        payload = grade.get("match") if track == tracks[0] else grade
        return payload.get("matched") if payload and grade.get("status") == "OK" else None

    failed = [u for u in homes if all(verdict([count(qwen,u,a,t) for t in tracks], cards[u]["positions"]) == "fail"
                                     for a in ("KEEP","EMPTY"))]
    assert len(failed) == 17
    output = {}
    all_directions = {u:[] for u in failed}
    for t in tracks:
        tally = Counter()
        patterns = Counter()
        feasibility = Counter()
        for u in failed:
            n = cards[u]["positions"]
            values = [count(r,u,a,t) for r in (qwen,gpt) for a in ("KEEP","EMPTY")]
            if None in values:
                continue
            assert all(0 <= v <= n for v in values)
            tally["tasks"] += 1
            tally["positions"] += n
            differences = [values[0]-values[1], values[2]-values[3]]
            for judge, delta in zip(("Qwen","GPT-4.1"), differences):
                tally[judge] += delta
            signs = ["gain" if d>0 else "loss" if d<0 else "tie" for d in differences]
            patterns["/".join(signs)] += 1
            if t == "DetailedJudge" and signs == ["loss", "gain"]:
                directions = []
                for result in (qwen, gpt):
                    scores = [result["grades"][t][u][a].get("FM") for a in ("KEEP","EMPTY")]
                    if None in scores:
                        directions.append("missing")
                    else:
                        directions.append("lower" if scores[0] < scores[1] else "higher" if scores[0] > scores[1] else "equal")
                feasibility["/".join(directions)] += 1
            all_directions[u].extend(signs)
        output[t] = {"common":dict(tally),"Qwen_then_GPT_direction":dict(sorted(patterns.items()))}
        if t == "DetailedJudge":
            output[t]["feasibility_penalty_on_loss_gain"] = dict(sorted(feasibility.items()))
    complete = [s for s in all_directions.values() if len(s)==4]
    output["all_four"] = {"complete": len(complete),
                          "strictly_positive_on_all": complete.count(["gain"]*4),
                          "strictly_negative_on_all": complete.count(["loss"]*4)}
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("coordinator_key",type=Path)
    a = p.parse_args()
    print(json.dumps(summarize(a.root, a.coordinator_key), indent=2))
