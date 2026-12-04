"""Apply a hindsight exposure choice made on one rubric to identical draws on the other three."""
from collections import defaultdict
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def matched(record, track):
    if record.get("status") == "OK":
        return (record.get("match") or {}).get("matched") if track == "DetailedJudge" else record.get("matched")
    return None


def analyze(runs):
    cards = read(runs / "unified_development_panel_v1/private/FROZEN.json")["cards"]
    ledgers = [read(runs / name / "private/SETTLED.json") for name in
               ("qamc_p_fixed_writer_qwen_grading_v1", "qamc_p_fixed_writer_history_v1_independent")]
    assert ledgers[0]["writers"] == ledgers[1]["writers"]
    groups = defaultdict(list)
    positions = 0
    totals = [[0, 0] for _ in range(4)]
    for uid in ledgers[0]["writers"]:
        c = cards[uid]
        assert c["partition"] == "development" and c["domain"] == "RPEval"
        scores = []
        for ledger in ledgers:
            for track in ("DetailedJudge", "Figure14Judge"):
                row = ledger["grades"][track].get(uid, {})
                scores.append([matched(row.get(a, {}), track) for a in ("EMPTY", "KEEP")])
        if any(None in pair for pair in scores):
            continue
        assert all(0 <= v <= c["positions"] for pair in scores for v in pair)
        for acc, pair in zip(totals, scores):
            for a, value in enumerate(pair):
                acc[a] += value
        groups[json.dumps(c["task"], sort_keys=True)].append([k-e for e,k in scores])
        positions += c["positions"]

    # Increment from varying exposure by history over one action for the whole task.
    # Each policy uses only the named development score when making its hindsight choice.
    results = {}
    for default_keep in (False, True):
        def choose(diff):
            return diff > 0 or (default_keep and diff == 0)
        matrix = []
        for train in range(4):
            change = [0] * 4
            for rows in groups.values():
                family_choice = choose(sum(r[train] for r in rows))
                for r in rows:
                    extra_keep = int(choose(r[train])) - int(family_choice)
                    for test in range(4):
                        change[test] += extra_keep * r[test]
            matrix.append(change)
        results["keep_on_tie" if default_keep else "empty_on_tie"] = matrix
    family_best = []
    history_best = []
    for t, (empty_total, _) in enumerate(totals):
        family_best.append(empty_total + sum(max(0, sum(r[t] for r in rows)) for rows in groups.values()))
        history_best.append(empty_total + sum(max(0, r[t]) for rows in groups.values() for r in rows))
    for matrix in results.values():
        assert all(matrix[t][t] == history_best[t] - family_best[t] for t in range(4))
    return dict(family_best=family_best, history_best=history_best, enrolled=len(ledgers[0]["writers"]), common=sum(map(len,groups.values())),
                positions=positions, task_groups=len(groups), repeated=sum(len(g)>1 for g in groups.values()),
                tracks=["Qwen Detailed","Qwen Figure14","GPT-4.1 Detailed","GPT-4.1 Figure14"],
                totals_empty_keep=totals, history_minus_family=results)


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2))
