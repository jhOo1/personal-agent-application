"""Compare delivered KEEP and EMPTY on the same task across both graders and tracks."""
from collections import Counter
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def summarize(root):
    cards = read(root / "unified_development_panel_v1/private/FROZEN.json")["cards"]
    ledgers = [read(root / run / "private/SETTLED.json") for run in
               ("qamc_p_fixed_writer_qwen_grading_v1", "qamc_p_fixed_writer_history_v1_independent")]
    assert ledgers[0]["writers"] == ledgers[1]["writers"]
    out = {}
    for uid, delivery in ledgers[0]["writers"].items():
        c = cards[uid]
        assert c["domain"] == "RPEval" and c["partition"] == "development"
        bucket = out.setdefault(c["stratum"], Counter())
        bucket["assigned"] += 1
        differences = []
        for ledger in ledgers:
            for track in ("DetailedJudge", "Figure14Judge"):
                grades = ledger["grades"][track].get(uid, {})
                scores = []
                for arm in ("KEEP", "EMPTY"):
                    grade = grades.get(arm, {})
                    if delivery.get(arm) == "OK" and grade.get("status") == "OK":
                        item = grade.get("match") if track == "DetailedJudge" else grade
                        if item and type(item.get("matched")) is int:
                            scores.append((item["matched"], item["positions"]))
                if len(scores) == 2:
                    assert scores[0][1] == scores[1][1] == len(c["sources"])
                    differences.append(scores[0][0] - scores[1][0])
        if len(differences) != 4:
            label = "missing"
        elif min(differences) == max(differences) == 0:
            label = "all_tie"
        elif min(differences) >= 0:
            label = "keep_weakly_dominates"
        elif max(differences) <= 0:
            label = "empty_weakly_dominates"
        else:
            label = "sign_reversal"
        bucket[label] += 1
        if len(differences) == 4:
            bucket["strict_keep_all_four"] += min(differences) > 0
            bucket["strict_empty_all_four"] += max(differences) < 0
    return out


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, sort_keys=True))
