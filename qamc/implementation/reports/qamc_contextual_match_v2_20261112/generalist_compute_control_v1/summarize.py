"""Compare the completed controls to the unchanged independent and joint endpoints."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import json


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
CURRENT = ROOT / HERE.name
HELP = run_path(str(HERE.parent / "shared_task_expert_v1" / "summarize.py"))
PAIRS = (
    ("INDEPENDENT_MEMORY_ROUTE", "GENERAL_MATCHED"),
    ("INDEPENDENT_MEMORY_ROUTE", "GENERAL_ONE"),
    ("GENERAL_MATCHED", "GENERAL_ONE"),
    ("GENERAL_MATCHED", "SHARED_MEMORY_ROUTE"),
    ("GENERAL_MATCHED", "ADAPTIVE"),
)


def read(path):
    return json.loads(path.read_bytes())


def paired(cards, by_key, left, right):
    totals = (Counter(), Counter())
    clean = (Counter(), Counter())
    group_deltas = Counter()
    status = Counter()
    for card in cards:
        uid = card["uid"]
        a, b = by_key[uid, left], by_key[uid, right]
        if any(r["benchmark"] != card["domain"] or r["group"] != card["group"] for r in (a, b)):
            raise ValueError("Changed evaluation roster identity")
        status["source_set_changed"] += a["visible_ids"] != b["visible_ids"]
        if a["actor_status"] == b["actor_status"] == "OK":
            status["valid_answer_pairs"] += 1
            status["answer_changed"] += a["answer_sha256"] != b["answer_sha256"]
        scores = (HELP["metrics"](a), HELP["metrics"](b))
        if any(s is None for s in scores):
            status["missing_pairs"] += 1
            continue
        HELP["check_denominators"](scores)
        delta = scores[0]["primary"] - scores[1]["primary"]
        group_deltas[card["group"]] += delta
        status["loss" if delta < 0 else "win" if delta > 0 else "tie"] += 1
        for count, score in zip(totals, scores, strict=True):
            count.update(score)
        if not a.get("score_flags") and not b.get("score_flags"):
            status["flag_free_pairs"] += 1
            for count, score in zip(clean, scores, strict=True):
                count.update(score)
    group_status = Counter("loss" if d < 0 else "win" if d > 0 else "tie" for d in group_deltas.values())
    return {"assigned": len(cards), "first": totals[0], "second": totals[1], "paired": status,
            "group_outcomes": group_status, "flag_free_first": clean[0], "flag_free_second": clean[1]}


def main():
    plan = read(CURRENT / "private/FROZEN.json")
    data = [
        read(ROOT / run / "private/SETTLED.json")
        for run in ("shared_task_expert_v1", "routed_specialist_contracts_v1", HERE.name)
    ]
    cards = plan["cards"]
    rows = {(row["uid"], row["method"]): row for trial in data for row in trial["rows"]}
    if len(cards) != 26 or len(rows) != 182:
        raise ValueError("Expected 26 tasks with all seven logical arms")
    scopes = defaultdict(list)
    for card in cards:
        domain = card["domain"]
        scopes[domain].append(card)
        scopes[f'{domain}/{card["stratum"]}'].append(card)
    cost = {}
    for phase in plan["limits"]:
        records = [read(p) for p in (CURRENT / phase / "visible").glob("*/record.json")]
        usage = [(row.get("usage") or {}).get("total_tokens") for row in records]
        cost[phase] = {"states": Counter(record["status"] for record in records),
                       "reported_tokens": sum(x for x in usage if x is not None),
                       "unknown_usage": usage.count(None),
                       "automatic_retries": sum(row.get("automatic_retries", 0) for row in records)}
    print(json.dumps({"scopes": {scope: {f"{a}_vs_{b}": paired(group, rows, a, b) for a, b in PAIRS}
                                 for scope, group in scopes.items()},
                      "dispatch": data[-1]["dispatch"], "cost": cost}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
