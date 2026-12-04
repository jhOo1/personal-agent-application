"""Summarize logical round trips for the synchronous reference implementations."""
from collections import Counter
import json
from math import ceil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def summarize(report):
    histograms = {name: Counter({int(k): v for k, v in hist.items()})
                  for name, hist in report["calls_per_task"].items()}
    histograms["Combined"] = sum(histograms.values(), Counter())
    result = {}
    for name, hist in histograms.items():
        values = sorted(hist.elements())
        total = sum(values)
        counts = report["total_calls"]
        assert total == (sum(counts.values()) if name == "Combined" else counts[name])
        result[name] = {"tasks": len(values), "calls": total,
                        "p50": values[ceil(.50 * len(values)) - 1],
                        "p95": values[ceil(.95 * len(values)) - 1],
                        "maximum": values[-1], "six_call_tasks": hist[6]}
    return result


if __name__ == "__main__":
    original = json.loads((HERE / "DEPLOYMENT_COST.json").read_bytes())
    scheduled = json.loads((HERE / "SCHEDULED_REPLAY.json").read_bytes())["scheduled"]
    print(json.dumps({"original": summarize(original), "scheduled": summarize(scheduled)}, indent=2))
