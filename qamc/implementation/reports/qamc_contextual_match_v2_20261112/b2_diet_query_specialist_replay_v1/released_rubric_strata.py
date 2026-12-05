"""Post-hoc paired analysis of frozen development grades; no generation or grading."""
import json
from collections import Counter
from runpy import run_path

from released_rubric_anchor import HERE, ROOT, RUN, read


def summarize():
    replay = run_path(str(HERE.parent / "b2_rpe_author_aggregate_v1/replay.py"))
    parse = replay["author_parser"]()
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    cells = read(RUN / "private/SETTLED.json")["Detailed"]
    result = {}
    for label in ("all_A", "B_only", "contains_C"):
        cohort = [uid for uid in cells if cards[uid]["stratum"] == label]
        assert len(cohort) == len({cards[u]["group"] for u in cohort}) == 6
        row = Counter(tasks=len(cohort))
        for uid in cohort:
            match = {}
            for arm in ("anchor", "rp"):
                cell = cells[uid][arm]
                assert cell["status"] == "OK"
                grade = parse(cell["answer"])
                n, m = map(int, grade["match"].split("/"))
                assert 0 <= n <= m
                assert type(grade["full_match"]) is bool
                row[arm + "_match"] += n
                row[arm + "_denominator"] += m
                row[arm + "_whole"] += int(grade["full_match"])
                for key in ("UPB", "OPB", "FM"):
                    value = int(grade[key])
                    assert 0 <= value <= 5
                    row[arm + "_" + key] += value
                match[arm] = (n, m)
            if all(m == cards[uid]["positions"] for n, m in match.values()):
                row["denominator_aligned_tasks"] += 1
                row["aligned_positions"] += cards[uid]["positions"]
                row["aligned_delta"] += match["anchor"][0] - match["rp"][0]
        result[label] = dict(row)
    assert sum(row["tasks"] for row in result.values()) == len(cells)
    return result


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
