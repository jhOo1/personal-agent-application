"""Recompute aggregate scores and dispatch accounting from the private settlement."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
RANK_AUDIT = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))
TRACKS = RANK_AUDIT["TRACKS"]
ARMS = ("NATIVE", "DIRECT", "GRAPH", "SCOPED")
PAIRS = (("SCOPED", "DIRECT"), ("SCOPED", "GRAPH"), ("SCOPED", "NATIVE"),
         ("DIRECT", "NATIVE"), ("GRAPH", "DIRECT"))
read, score, pair = (RANK_AUDIT[key] for key in ("read", "score", "pair"))


def common(rows, track):
    matched = [r for r in rows if all(score(r, a, t) is not None for a in ARMS for t in TRACKS)]
    totals = {}
    for arm in ARMS:
        valid = [score(r, arm, track) for r in matched]
        counts = Counter()
        for item in valid:
            counts.update(item["metrics"])
        totals[arm] = {"match": sum(r["matched"] for r in valid),
                       "exact": sum(r["exact"] for r in valid), "severity": counts}
    return {"tasks": len(matched), "positions": sum(r["positions"] for r in matched),
            "groups": len({r["group"] for r in matched}), "arms": totals}


def accounting():
    stats = {}
    for stage in sorted(RUN.iterdir()):
        found = [read(p) for p in stage.glob("visible/*/record.json")]
        if found:
            usage = [(r.get("usage") or {}).get("total_tokens") for r in found]
            stats[stage.name] = {"physical": len(found), "status": Counter(r["status"] for r in found),
                                 "reported_tokens": sum(x for x in usage if x is not None),
                                 "unknown_usage": usage.count(None),
                                 "retries": sum(r.get("automatic_retries", 0) for r in found)}
    return stats


def main():
    result = {"requests": accounting()}
    path = RUN / "private" / "SETTLED.json"
    if path.exists():
        data = read(path)
        rows = data["rows"]
        result["dispatch_counts"] = data["dispatch_counts"]
        result["status"] = {"proposal": Counter(r["proposal"] for r in rows),
                            "upper": Counter(r["upper"] for r in rows),
                            "actors": {arm: Counter(r["arms"][arm]["actor"] for r in rows) for arm in ARMS}}
        result["admitted_sources"] = Counter(r["admitted"] for r in rows)
        effects = Counter()
        for row in rows:
            effects.update(row["effects"].get("SCOPED", {}))
        result["state_enforcement"] = effects
        result["panels"] = {}
        for key in ("ALL", "A", "B", "C"):
            selected = [r for r in rows if key == "ALL" or r["stratum"] == key]
            result["panels"][key] = {
                track: {"all_arms_both_tracks": common(selected, track),
                        "paired": {a + "_vs_" + b: pair(selected, track, a, b) for a, b in PAIRS}}
                for track in TRACKS
            }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
