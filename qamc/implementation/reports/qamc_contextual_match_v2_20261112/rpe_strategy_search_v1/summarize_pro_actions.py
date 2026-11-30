"""Aggregate complete-answer and paired source effects for the settled Pro run."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from qamc.common import ROOT, sha
from summarize_pilot import TRACKS, match


HERE = Path(__file__).resolve().parent
EXTERNAL = HERE.parent / "rpe_external_coverage_v1"
FLASH = HERE.parent / "rpe_figure17_coverage_v1"
PRO = ROOT / "runs" / HERE.parent.name / HERE.name / "DeepSeekProOpen" / "private"
CONTRACTS = ("COMMON", "FIGURE17")
PRO_METHODS = tuple(f"PRO_{name}" for name in CONTRACTS)


def read(path):
    return json.loads(path.read_text())


def pool(settled):
    plan = read(PRO / "PLAN.json")
    plan_hash = sha(plan)
    if settled["scores"]["plan_sha256"] != plan_hash:
        raise ValueError("Pro settlement and freeze differ")
    bridge = run_path(str(EXTERNAL / "compare.py"))
    allowed = {u for u, _, _ in plan["requests"]}
    archives = {}
    for wave in (1, 2, 3):
        name = f"WAVE{wave}.json"
        for case in bridge["scores"](read(EXTERNAL/name), read(FLASH/name)):
            if case["uid"] in allowed:
                archives[case["uid"]] = case
    if archives.keys() != allowed or sha(archives) != plan["score_archive"]:
        raise ValueError("Frozen score references drifted")
    rows = {(r["uid"], r["strategy"]): r for r in settled["rows"]}
    if rows.keys() != {(u, arm) for u in allowed for arm in CONTRACTS}:
        raise ValueError("Settled Pro outcome roster drifted")
    for uid, case in sorted(archives.items()):
        n = case["positions"]
        ratings = {m: tuple(case["ratings"][t][m] for t in TRACKS) for m in bridge["METHODS"]}
        for contract in CONTRACTS:
            row = rows[uid, contract]
            if row["positions"] != n or row["stratum"] != case["stratum"] or not row["history_open"]:
                raise ValueError("Wrong Pro denominator or stratum")
            ratings[f"PRO_{contract}"] = tuple(match(row["scores"], n, t) for t in TRACKS)
        yield {"uid": uid, "group": case["group"], "stratum": case["stratum"], "n": n, "ratings": ratings}


def resolved(rows, methods):
    return [r for r in rows if all(None not in r["ratings"][m] for m in methods)]


def counts(rows, methods):
    return {"tasks": len(rows), "groups": len({r["group"] for r in rows}),
            "positions": sum(r["n"] for r in rows),
            "match": {m: [sum(r["ratings"][m][j] for r in rows) for j in range(2)] for m in methods},
            "both_exact": {m: sum(r["ratings"][m] == (r["n"], r["n"]) for r in rows) for m in methods}}


def category(diffs):
    if min(diffs) > 0:
        return "win_both"
    if max(diffs) < 0:
        return "lose_both"
    if min(diffs) >= 0 and max(diffs) > 0:
        return "win_and_tie"
    if max(diffs) <= 0 and min(diffs) < 0:
        return "lose_and_tie"
    return "tie" if not any(diffs) else "mixed"


def paired(rows, candidate, baseline):
    matched = resolved(rows, (candidate, baseline))
    roots = defaultdict(lambda: [0, 0])
    outcomes = Counter()
    for r in matched:
        delta = tuple(a-b for a, b in zip(r["ratings"][candidate], r["ratings"][baseline]))
        outcomes[category(delta)] += 1
        for j, d in enumerate(delta):
            roots[r["group"]][j] += d
    return {**counts(matched, (candidate, baseline)), "task_outcomes": dict(outcomes),
            "group_outcomes": dict(Counter(category(x) for x in roots.values()))}


def main():
    settled = read(PRO / "SETTLED.json")
    rows = list(pool(settled))
    methods = tuple(rows[0]["ratings"])
    strict = resolved(rows, methods)
    result = {"track_order": TRACKS, "plan_sha256": settled["scores"]["plan_sha256"],
              "strict": counts(strict, methods),
              "strict_strata": {s: counts([r for r in strict if r["stratum"] == s], methods) for s in "ABC"},
              "paired": {m: {base: paired(rows, m, base) for base in (m[4:], "IPE_C", "RPR_PAPER_FULL")}
                         for m in PRO_METHODS}}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
