"""Summarize only validated model votes, without raw answers or quotes."""
from collections import Counter
import json

from prepare_packets import ARMS, OUT, read


ROOT = OUT / "model_diagnostic"


def compare(row, baseline, candidate):
    if baseline == candidate:
        return "TIE_IDENTICAL"
    left, right = sorted((baseline, candidate), key=int)
    vote = next(p["result"] for p in row["pairs"] if (p["left"], p["right"]) == (left, right))
    if vote in ("LEFT", "RIGHT"):
        winner = left if vote == "LEFT" else right
        return "NATIVE_WIN" if winner == baseline else "NATIVE_LOSS"
    return vote


def summarize_route(directory, cases):
    stages = {stage: read(directory / stage / "RESULTS.json")
              if (directory / stage / "RESULTS.json").is_file() else {} for stage in ("Scope", "Answers")}
    rows = []
    for case in cases:
        scope, answer = (stages[phase].get(case["case"], {"status": "UNISSUED"})
                         for phase in ("Scope", "Answers"))
        row = {"case": case["suffix"], "scope_status": scope["status"], "answer_status": answer["status"],
               "scope_roles": {k: v["role"] for k, v in scope.get("vote", {}).get("scope", {}).items()},
               "answers": {a: None for a in ARMS}, "pairs": {}}
        if answer["status"] == "OK":
            vote, slots = answer["vote"], case["slot"]
            row["answers"] = {arm: {k: v for k, v in vote["answers"][slots[arm]].items()
                                    if k not in {"quote", "reason"}} for arm in ARMS}
            row["pairs"] = {a: compare(vote, slots["NATIVE"], slots[a]) for a in ("FULL", "MEMGATE")}
        rows.append(row)
    records = [read(p) for p in directory.glob("*/visible/*/record.json")]
    usage = [(r.get("usage") or {}).get("total_tokens") for r in records]
    return {"rows": rows, "paired": {a: Counter(r["pairs"].get(a, "UNKNOWN_UNAVAILABLE") for r in rows)
                                   for a in ("FULL", "MEMGATE")},
            "requests": len(records), "transport": Counter(r["status"] for r in records),
            "reported_tokens": sum(n for n in usage if n is not None),
            "usage_unknown": usage.count(None),
            "automatic_retries": sum(r["automatic_retries"] for r in records)}


if __name__ == "__main__":
    frozen = read(ROOT / "FROZEN.json")
    out = {route: summarize_route(ROOT / route, frozen["cases"])
           for route in frozen["routes"] if (ROOT / route).is_dir()}
    print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
