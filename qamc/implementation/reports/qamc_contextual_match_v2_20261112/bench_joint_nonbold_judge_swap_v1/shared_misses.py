"""Identify repeated non-bold failures shared by both methods and both grading procedures."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys


def audit(research):
    base = research / "reports/qamc_contextual_match_v2_20261112"
    sys.path[:0] = [str(research / "src"), str(research), str(research / "scripts"),
                    str(base / "benchpres_repeat_matched_v1")]
    with redirect_stdout(StringIO()):
        data = run_path(str(base / "bench_joint_nonbold_judge_swap_v1/swap.py"))
    counts = Counter()
    recurrent = []
    for uid, attrs in data["refs"].items():
        for pos, (attribute, eligible) in enumerate(attrs):
            if not eligible or data["BOLD"].search(attribute):
                continue
            states = []
            for draw in data["run"].REPEATS:
                key = data["token"](data["seed"], "census-slot", uid, draw, pos)[:24]
                slot = data["slots"][key]
                qwen, second = [], []
                for method in (data["run"].GATE, data["run"].PAPER):
                    arm = slot["arms"].get(method, {})
                    qwen.append(arm.get("original") if slot["was_original_common"] else None)
                    second.append(data["labels"].get(arm.get("request_sha256")))
                states.append((qwen, second))
            votes = [q + g for q, g in states]
            counts["assigned"] += 1
            counts["complete"] += all(None not in v for v in votes)
            lower = sum(v == [0]*4 for v in votes)
            upper = sum(1 not in v for v in votes)
            counts["certain_all_three"] += lower == 3
            counts["possible_all_three"] += upper == 3
            counts["certain_at_least_twice"] += lower >= 2
            if all(q == [0,0] for q, _ in states):
                recurrent.append(dict(task=uid.split("/")[-1][:8],
                                      second_passes=[sum(g[m] == 1 for _,g in states) for m in (0,1)],
                                      second_unknown=[sum(g[m] is None for _,g in states) for m in (0,1)]))
    return dict(three_draw_task_attributes=counts, original_shared_misses=recurrent)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
