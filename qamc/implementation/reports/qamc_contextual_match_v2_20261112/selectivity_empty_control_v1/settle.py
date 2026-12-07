"""Aggregate matched grades without exporting letters or profile identifiers."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "selectivity_withdrawal_v1"))
from summarize import FIELDS, metrics, read


def summarize(root):
    folders = ["selectivity_withdrawal_v1", "selectivity_name_only_control_v1", here.name]
    cells = defaultdict(dict)
    groups = {}
    for folder in folders:
        settled = read(root / folder / "private/SETTLED.json")
        for row in settled["rows"]:
            uid = row["uid"]
            assert row["method"] not in cells[uid]
            cells[uid][row["method"]] = metrics(row)
            groups[uid] = row["group"]
    assert len(cells) == 31
    sums = defaultdict(Counter)
    changes = Counter()
    profile = defaultdict(int)
    anonymous = defaultdict(list)
    n = 0
    bounds = [0, 0]
    arms = {"FULL", "WITHDRAW", "EMPTY", "NAME_ONLY"}
    for uid, scores in cells.items():
        assert set(scores) == arms
        anonymous[groups[uid]].append({arm: scores[arm] for arm in sorted(arms)})
        s, e = scores["WITHDRAW"], scores["EMPTY"]
        bounds[0] += (s[-1] if s else 0) - (e[-1] if e else 1)
        bounds[1] += (s[-1] if s else 1) - (e[-1] if e else 0)
        if any(v is None for v in scores.values()):
            continue
        assert len({v[1:4:2] for v in scores.values()}) == 1
        n += 1
        for arm, values in scores.items():
            sums[arm].update(dict(zip((*FIELDS, "joint"), values)))
        diff = s[-1] - e[-1]
        changes[diff] += 1
        profile[groups[uid]] += diff
    ledger = settled["ledger"]
    return dict(anonymous_profiles=sorted((sorted(rows, key=lambda r: json.dumps(r)) for rows in anonymous.values()), key=lambda rows: json.dumps(rows)),
                assigned=len(cells), common=n, totals=sums, selected_minus_empty=changes,
                profile_net=sorted(profile.values()), all_assigned_difference_bounds=bounds,
                new_requests=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                unknown_usage=sum(not r.get("usage") for r in ledger),
                retries=sum(r["automatic_retries"] for r in ledger))


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1]) / "runs" / here.parent.name), indent=2))
