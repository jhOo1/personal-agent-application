"""Read the new and original score cells without changing either protocol."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
RUN = ROOT / HERE.name
ARMS = ("NATIVE", "MEMGATE", "FULL")
HELPERS = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))
read, score, pair = (HELPERS[key] for key in ("read", "score", "pair"))


def summarize(rows, tracks):
    return {track: {
        "match_on_all_arm_intersection": {
            "tasks": len(common),
            "positions": sum(r["positions"] for r in common),
            "match": {arm: sum(score(r, arm, track)["matched"] for r in common) for arm in ARMS},
            "full_match": {arm: sum(score(r, arm, track)["exact"] for r in common) for arm in ARMS},
        },
        "paired": {arm: pair(rows, track, arm, "NATIVE") for arm in ARMS[1:]},
        "availability": {arm: Counter(HELPERS["grade_status"](r, arm, track) for r in rows) for arm in ARMS},
    } for track in tracks
        for common in [[r for r in rows if all(score(r, arm, track) is not None for arm in ARMS)]]}


def contrast(older, newer, tracks):
    result = {}
    for track in tracks:
        common = [uid for uid, row in newer.items() if all(
            score(item, arm, track) is not None for item in (older[uid], row) for arm in ARMS)]
        result[track] = dict(tasks=len(common), positions=sum(newer[u]["positions"] for u in common), **{
            alias: {arm: sum(score(rows[u], arm, track)["matched"] for u in common) for arm in ARMS}
            for alias, rows in (("gpt-4.1", older), ("qwen3.8-flash", newer))})
    return result


def main():
    original = {r["uid"]: r for r in read(ROOT / "figure17_memgate_wide_v1/private/SETTLED.json")["rows"]}
    settled = read(RUN / "private/SETTLED.json")
    rows = settled["rows"]
    qwen = {r["uid"]: r for r in rows}
    if len(qwen) != 12 or any(original[u]["positions"] != r["positions"] for u, r in qwen.items()):
        raise ValueError("New and original task positions do not match")
    tracks = HELPERS["TRACKS"]
    scopes = {scope: summarize([r for r in rows if r["stratum"] == scope or scope == "all"], tracks)
              for scope in ("all", "A", "B", "C")}
    records = [read(f) for track in tracks for f in (RUN / track / "visible").glob("*/record.json")]
    usage = [(r.get("usage") or {}).get("total_tokens") for r in records]
    print(json.dumps({"scopes": scopes, "older_newer_intersection": contrast(original, qwen, tracks),
                      "dispatch": settled["dispatch"], "new_physical": len(records),
                      "transport": Counter(r["status"] for r in records),
                      "reported_tokens": sum(x for x in usage if x is not None),
                      "unknown_usage": usage.count(None),
                      "retries": sum(r.get("automatic_retries", 0) for r in records)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
