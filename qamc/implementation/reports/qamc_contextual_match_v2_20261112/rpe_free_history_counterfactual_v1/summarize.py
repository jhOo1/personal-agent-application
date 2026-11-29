"""Compare the diagnostic control with the saved same-prompt history answers."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path


MODULE = Path(__file__).resolve().parent.with_name("rpe_late_choice_v1") / "summarize.py"
strict = run_path(str(MODULE))["strict"]
TRACKS = ("detail", "figure")
ARMS = ("baseline", "history", "task_only")
SEVERITIES = {"detail": ("OPB", "UPB", "FM"), "figure": ("FB", "UPB", "LF")}


def compare(rows):
    result = {}
    for track in TRACKS:
        totals, directions, statuses = Counter(), Counter(), Counter()
        groups = defaultdict(int)
        for row in rows:
            values = {a: strict(row[a], track) for a in ARMS}
            for a, n in values.items():
                statuses[a + "/" + ("strict" if n is not None else "missing")] += 1
            h, t, width = values["history"], values["task_only"], row["positions"]
            totals["allocated_positions"] += width
            totals["min_history_minus_task"] += (h if h is not None else 0) - (t if t is not None else width)
            totals["max_history_minus_task"] += (h if h is not None else width) - (t if t is not None else 0)
            if None in values.values():
                continue
            totals.update(tasks=1, positions=width)
            directions[("win" if h > t else "loss" if h < t else "tie")] += 1
            groups[row["group"]] += h - t
            for a, n in values.items():
                totals[a + "/match"] += n
                g = row[a][track]
                measures = g if track == "detail" else g["severity"]
                for name in SEVERITIES[track]:
                    if type(measures.get(name)) in (int, float):
                        totals[f"{a}/{name}"] += measures[name]
                        totals[f"{a}/{name}/available"] += 1
        result[track] = dict(totals=totals, strict=statuses, history_direction=directions, groups={
            "win": sum(x > 0 for x in groups.values()), "loss": sum(x < 0 for x in groups.values()),
            "tie": sum(x == 0 for x in groups.values())})
    return result


def summarize(source):
    rows = source["rows"]
    assert len(rows) == len({row["uid"] for row in rows}) == 26
    paired = [r for r in rows if all(r[a]["answer_sha256"] for a in ("task_only", "history"))]
    subgroup = {k: [r for r in rows if r["stratum"] == k] for k in "ABC"}
    joint = [r for r in rows if all(strict(r[a], t) is not None for a in ARMS for t in TRACKS)]
    return dict(allocation=Counter(r["stratum"] for r in rows),
                same_exact_answers=sum(r["history"]["answer_sha256"] == r["task_only"]["answer_sha256"] for r in paired),
                paired_answers=len(paired), joint=compare(joint), outcomes={"all": compare(rows), **{k: compare(v) for k,v in subgroup.items()}},
                accounting={k:v for k,v in source.items() if k != "rows"})


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    a = p.parse_args()
    print(json.dumps(summarize(json.loads(a.source.read_bytes())), indent=2, sort_keys=True))
