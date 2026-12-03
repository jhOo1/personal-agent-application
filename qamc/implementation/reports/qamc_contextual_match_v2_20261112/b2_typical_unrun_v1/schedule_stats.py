"""Inspect transport timestamps and numeric limits without reading tasks or grades."""
from collections import Counter
import json
import time

from trial import PREVIOUS, PRIVATE, read


def stats(rows, now):
    if not rows:
        return {"requests": 0}
    begins = sorted(r["started_unix"] for r in rows)
    inflight = 0
    peak = 0
    events = []
    elapsed = 0
    end = begins[0]
    for r in rows:
        begin = r["started_unix"]
        finish = begin + r["elapsed_seconds"] if "elapsed_seconds" in r else now
        events.extend([(begin, 1), (finish, -1)])
        end = max(end, finish)
        elapsed += finish - begin
    for _, delta in sorted(events):
        inflight += delta
        peak = max(peak, inflight)
    span = end - begins[0]
    return {"requests": len(rows), "observed_peak": peak,
            "mean_in_flight": round(elapsed / span, 2) if span else None,
            "dispatch_per_minute": round((len(rows)-1) * 60 / (begins[-1] - begins[0]), 2)
                if begins[-1] > begins[0] else None,
            "wall_requests_per_minute": round(len(rows)*60/span, 2) if span else None,
            "statuses": dict(Counter(r["status"] for r in rows)),
            "http_429": sum(r.get("http_status") == 429 for r in rows),
            "retries": sum(r["automatic_retries"] for r in rows)}


def summarize():
    now = time.time()
    rows = [read(p) for p in (PRIVATE/"transport/visible").glob("*/record.json")]
    before = [read(p) for p in (PREVIOUS/"transport/visible").glob("*/record.json")]
    epochs = sorted(read(p)["started_unix"] for p in (PRIVATE/"schedule_epochs").glob("*.json"))
    cut = epochs[0] if epochs else float("inf")
    limits = {}
    for path in (PRIVATE/"transport/visible").glob("*/numeric_limits.json"):
        for key, value in read(path).items():
            limits.setdefault(key, set()).add(value)
    return {"prior_six": stats(before, now), "panel_eight": stats([r for r in rows if r["started_unix"] < cut], now),
            "panel_twenty": stats([r for r in rows if r["started_unix"] >= cut], now),
            "panel_total": stats(rows, now), "returned_limit_headers": {k: sorted(v) for k,v in limits.items()},
            "scored_slots": sum(1 for _ in (PRIVATE/"scores").glob("*.json")), "assigned_slots": 140}


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, sort_keys=True))
