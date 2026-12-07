"""Summarize settled first draws without exposing letters, ballots or personal data."""
from collections import Counter
from pathlib import Path
import json
import sys
from replay import development_rows, measure, read


def main(repo):
    root = repo / "runs" / Path(__file__).resolve().parent.parent.name / "letter_verification_clause_v1"
    settled = read(root / "private/SETTLED.json")
    rows = {(r["uid"], r["method"]): r for r in settled["rows"]}
    base = {u: (info["group"], drafts["hybrid"]) for u, info, _, drafts in development_rows(repo)
            if all(r and r.get("score") for r in drafts.values())}
    assert len(base) == 29 and len(rows) == 58
    complete = [u for u in base if all(rows[u, a]["score"] for a in ("ordinary", "verify"))]
    totals = {}
    changes = {}
    for a in ("hybrid", "ordinary", "verify"):
        counts = Counter()
        for u in complete:
            source = base[u][1] if a == "hybrid" else rows[u, a]
            counts.update(measure(source["score"]))
        totals[a] = counts
        if a == "hybrid":
            continue
        edited = [u for u in base if rows[u, a]["answer"] != base[u][1]["answer"]]
        assert set(edited) == {u for u in base if rows[u, a]["edit_status"] == "edited"}
        changes[a] = dict(edited=len(edited),profiles=len({base[u][0] for u in edited}),
                          statuses=dict(Counter(rows[u, a]["edit_status"] for u in base)))
    paired_outcomes = {}
    for a in ("ordinary", "verify"):
        for b in ("hybrid", "ordinary"):
            if a == b:
                continue
            diffs = []
            by_profile = Counter()
            for u in complete:
                left = measure(rows[u, a]["score"])["joint"]
                right = measure((base[u][1] if b == "hybrid" else rows[u, b])["score"])["joint"]
                diffs.append(left - right)
                by_profile[base[u][0]] += left - right
            paired_outcomes[a + "_vs_" + b] = dict(wins=diffs.count(1), ties=diffs.count(0),
                         losses=diffs.count(-1), profile_differences=sorted(by_profile.values()))
    bounds = {}
    for a in ("ordinary", "verify"):
        known = [u for u in base if rows[u, a]["score"]]
        wins = sum(measure(rows[u, a]["score"])["joint"] for u in known)
        bounds[a] = [wins, wins + len(base) - len(known)]
    calls = Counter()
    tokens = unknown = 0
    for f in root.glob("*/visible/*/record.json"):
        receipt = read(f)
        calls[(f.parents[2].name, receipt["status"])] += 1
        response = f.with_name("response.json")
        usage = read(response).get("usage") if response.exists() else None
        if usage and usage.get("total_tokens") is not None:
            tokens += usage["total_tokens"]
        else:
            unknown += 1
    print(json.dumps(dict(allocated=len(base), paired=len(complete), counts=totals, changes=changes,
                          paired_joint=paired_outcomes,joint_full_roster_bounds=bounds,receipt_counts={str(k):v for k,v in sorted(calls.items())},
                          reported_tokens=tokens,unknown_usage=unknown),indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
