"""Bound visible-position Match gains using only frozen per-answer counts."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from align_action_packets import align, load


def interval(total, n, k):
    return max(0, total - (n - k)), min(total, k)


def analyze(runs, pairs, key):
    visibility = align(runs, pairs, key)
    roster = {row["item"]: row["uid"] for row in load(key)}
    frames = load(runs / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    counts = defaultdict(lambda: defaultdict(Counter))
    for model, folder in (("Qwen", "qamc_p_fixed_writer_qwen_grading_v1"),
                          ("GPT4.1", "qamc_p_fixed_writer_history_v1_independent")):
        grades = load(runs / folder / "private/SETTLED.json")["grades"]
        for track, rows in grades.items():
            for pair in visibility[0]:
                uid = roster[pair["item"]]
                frame = frames[uid]["frames"]["DetailedJudge"]["messages"][-1]["content"]
                labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
                visible, = [set(pair[side]["visible_source_positions"]) for side in ("X", "Y")
                            if pair[side]["arm"] == "KEEP"]
                values = []
                for arm in ("EMPTY", "KEEP"):
                    value = rows.get(uid, {}).get(arm, {})
                    score = value.get("match", {}) if track == "DetailedJudge" else value
                    m = score.get("matched") if score else None
                    if value.get("status") == "OK" and type(m) is int:
                        assert score["positions"] == len(labels) and 0 <= m <= len(labels)
                        values.append((m,m))
                    else:
                        values.append((0,len(labels)))
                for group in ("A","B","C","BC","ABC"):
                    k = sum(labels[i-1] in group for i in visible)
                    if not k:
                        continue
                    (a,b),(c,d) = values
                    lower = interval(c,len(labels),k)[0] - interval(b,len(labels),k)[1]
                    upper = interval(d,len(labels),k)[1] - interval(a,len(labels),k)[0]
                    out = counts[model+"/"+track][group]
                    out.update(positions=k,tasks=1,missing=int(a!=b or c!=d),lower=lower,upper=upper,
                               forced_gain=int(lower>0), forced_loss=int(upper<0))
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("runs","pairs","key"):
        parser.add_argument(arg,type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.runs,args.pairs,args.key),sort_keys=True,indent=2))
