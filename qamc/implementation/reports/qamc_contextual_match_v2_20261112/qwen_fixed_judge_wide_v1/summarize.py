"""Summarize all allocated Qwen scores and the exact paired GPT-4.1 comparison."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
HELP = run_path(str(HERE.parent / "qwen_fixed_judge_crossover_v1/summarize.py"))
TRACKS = HELP["HELPERS"]["TRACKS"]
READ = HELP["read"]


def main():
    run = ROOT / HERE.name
    original = {r["uid"]: r for r in READ(ROOT / "figure17_memgate_wide_v1/private/SETTLED.json")["rows"]}
    settled = READ(run / "private/SETTLED.json")
    newer = {r["uid"]: r for r in settled["rows"]}
    if len(original) != 178 or original.keys() != newer.keys() or any(
        old["positions"] != newer[uid]["positions"] for uid, old in original.items()
    ):
        raise ValueError("Expected the exact original evaluation task allocation")
    scopes = {}
    for scope in ("all", "A", "B", "C", "open", "closed"):
        current = {uid: row for uid, row in newer.items()
                   if scope == "all" or row["stratum"] == scope
                   or (scope == "open" and row["history_open"])
                   or (scope == "closed" and not row["history_open"])}
        scopes[scope] = {"allocated_tasks": len(current), "positions": sum(r["positions"] for r in current.values()),
                         "available": HELP["summarize"](list(current.values()), TRACKS),
                         "same_answer_cross_judge": HELP["contrast"](original, current, TRACKS)}
    records = [READ(f) for track in TRACKS for f in (run / track / "visible").glob("*/record.json")]
    usage = [(row.get("usage") or {}).get("total_tokens") for row in records]
    print(json.dumps({"scopes": scopes, "dispatch": settled["dispatch"],
                      "transport": Counter(r["status"] for r in records),
                      "physical_requests": len(records), "unknown_usage": usage.count(None),
                      "reported_tokens": sum(x for x in usage if x is not None),
                      "retries": sum(r.get("automatic_retries", 0) for r in records)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
