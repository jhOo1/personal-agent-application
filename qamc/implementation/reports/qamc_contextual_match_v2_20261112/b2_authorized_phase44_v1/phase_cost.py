"""Report physical first draws and logical model use without publishing case or receipt IDs."""
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PRIVATE = REPO / "runs" / HERE.parent.name / HERE.name / "private"


def read(path):
    return json.loads(path.read_bytes())


def tally(records):
    stats = Counter()
    models = Counter()
    for record in records:
        stats["requests"] += 1
        stats["status_" + record["status"]] += 1
        stats["automatic_retries"] += record["automatic_retries"]
        usage = record.get("usage") or {}
        if isinstance(usage.get("total_tokens"), int):
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                if isinstance(usage.get(key), int):
                    stats[key] += usage[key]
        else:
            stats["usage_unknown"] += 1
        models.update(record.get("returned_models") or [])
    return {"counts": dict(stats), "returned_models": dict(models)}


def timing(records):
    events = []
    for r in records:
        if not isinstance(r.get("elapsed_seconds"), (int, float)) or not isinstance(r.get("started_unix"), (int, float)):
            continue
        start = r["started_unix"]
        events.extend([(start, 1), (start + r["elapsed_seconds"], -1)])
    if not events:
        return {"timed_requests": 0}
    events.sort()
    active = peak = 0
    for _, change in events:
        active += change
        peak = max(peak, active)
    return {"timed_requests": len(events) // 2, "observed_peak_overlapping_intervals": peak,
            "first_start_to_last_finish_seconds": round(events[-1][0] - events[0][0], 1)}


def main():
    reg = read(PRIVATE / "registration.json")
    domains = {m: d for d, methods in reg["methods"].items() for m in methods
               if sum(m in other for other in reg["methods"].values()) == 1}
    records = {}
    methods = defaultdict(dict)
    physical = set((PRIVATE / "transport/visible").glob("*/record.json"))
    for stage, folder in (("generation", "deliveries"), ("assessment", "scores")):
        paths = list((PRIVATE / folder).glob("*.json"))
        if len(paths) != sum(len(reg["methods"][d]) * n["phase_tasks"] for d, n in reg["allocation"].items()):
            raise ValueError("Incomplete allocation")
        grouped = defaultdict(list)
        for path in paths:
            data = read(path)
            delivery = data if stage == "generation" else read(PRIVATE / "deliveries" / path.name)
            method = delivery["method"]
            grouped[method]
            for binding in data["bindings"].values():
                recpath = REPO / binding["receipt_id"]
                if recpath not in records:
                    records[recpath] = read(recpath)
                grouped[method].append(records[recpath])
        for method, rows in sorted(grouped.items()):
            methods[method]["domain"] = domains.get(method, "all three")
            methods[method][stage] = tally(rows)
    if set(records) & physical != physical:
        raise ValueError("Unbound new receipts require separate accounting")
    archived = set(records) - physical
    return {
        "new_physical": tally(records[p] for p in physical),
        "new_physical_timing": timing(records[p] for p in physical),
        "reused_physical": tally(records[p] for p in archived),
        "logical_by_method": methods,
        "note": "Logical counts include reused and cross-arm shared calls, once per bound stage. Physical counts deduplicate across stages and methods; unknown usage is excluded from token sums."
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
