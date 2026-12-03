"""Measure experienced concurrency using physical receipts only, without reading grades."""
from collections import Counter
import json

from trial import PREVIOUS, PRIVATE, read


def transport_summary(folder):
    records = [read(p) for p in (folder / "transport/visible").glob("*/record.json")]
    events = []
    duration = 0
    for record in records:
        begin, elapsed = record.get("started_unix"), record.get("elapsed_seconds")
        if isinstance(begin, (int, float)) and isinstance(elapsed, (int, float)) and elapsed > 0:
            events.extend([(begin, 1), (begin+elapsed, -1)])
            duration += elapsed
    events.sort()
    active = peak = 0
    for _,delta in events:
        active += delta
        peak = max(peak,active)
    span = events[-1][0] - events[0][0] if events else 0
    return {"requests":len(records), "statuses":dict(Counter(r["status"] for r in records)),
            "automatic_retries":sum(r["automatic_retries"] for r in records),
            "observed_http_429":sum(r.get("http_status")==429 for r in records),
            "timed_requests":len(events)//2, "span_seconds":round(span,2),
            "max_requests_in_flight":peak,"mean_requests_in_flight":round(duration/span,2) if span else None,
            "timed_requests_per_minute":round(len(events)/2*60/span,2) if span else None}


if __name__ == "__main__":
    print(json.dumps({"stopped_release_six_workers":transport_summary(PREVIOUS),
                      "typical_eight_workers":transport_summary(PRIVATE)},sort_keys=True,indent=2))
