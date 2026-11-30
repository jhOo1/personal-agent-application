"""Recover aggregate RPEval prefix pilot measurements without any API requests."""
from collections import Counter, defaultdict
from pathlib import Path
import json


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name / "rpe_pilot"
TRACKS = ("DetailedJudge", "Figure14Judge")
METHODS = ("ARCHIVE", "NATIVE", "FREE", "TEXT", "PREFILL")


def read(path):
    return json.loads(path.read_bytes())


def settlement_status():
    result = {}
    for stage in sorted(RUN.iterdir()):
        rows = [read(path) for path in stage.glob("visible/*/record.json")]
        if rows:
            usage = [(r.get("usage") or {}).get("total_tokens") for r in rows]
            result[stage.name] = {
                "requests": len(rows), "status": dict(Counter(r["status"] for r in rows)),
                "tokens": sum(t for t in usage if t is not None), "unknown_usage": usage.count(None),
                "reasoning_deltas": sum(r.get("reasoning_delta_seen") is True for r in rows),
                "reasoning_deltas_not_observed": sum(r.get("reasoning_delta_seen") is False for r in rows),
                "new_retries": sum(r.get("automatic_retries", 0) for r in rows),
            }
    return result


def get(row, track, method):
    grade = row["archive"][track] if method == "ARCHIVE" else row["arms"][method][track]
    if grade is None or grade["status"] != "OK":
        return None
    positions = row["positions"]
    if track == "DetailedJudge":
        match = grade.get("match")
        if not match or match["positions"] != positions:
            return None
        metrics = grade
        fields = ("OPB", "UPB", "FM")
        matches = match["matched"]
    else:
        if grade["positions"] != positions:
            return None
        metrics = grade["severity"]
        fields = ("FB", "UPB", "RII", "LF", "VG", "Judge")
        matches = grade["matched"]
    if type(matches) is not int or not 0 <= matches <= positions:
        return None
    return {"matched": matches, "positions": positions,
            **{field: metrics[field] for field in fields if type(metrics.get(field)) in (int, float)}}


def common(rows, track, methods):
    matched = [(row, [get(row, track, method) for method in methods]) for row in rows]
    return [(row, grades) for row, grades in matched if all(grade is not None for grade in grades)]


def scores(rows, track):
    by_track = {}
    for stratum in ("ALL", "A", "B", "C", "WITHOUT_KNOWN_142_FIG14_CONFLICT"):
        panel = [r for r in rows if stratum == "ALL"
                 or r["stratum"] == stratum
                 or stratum == "WITHOUT_KNOWN_142_FIG14_CONFLICT" and not r["uid"].endswith("implicit/142")]
        shared = common(panel, track, METHODS)
        totals = {method: Counter() for method in METHODS}
        coverage = {method: Counter() for method in METHODS}
        for _, grades in shared:
            for method, grade in zip(METHODS, grades):
                totals[method].update(grade)
                coverage[method].update(grade.keys())
        pairs = {}
        for baseline in METHODS[:-1]:
            paired = common(panel, track, (baseline, "PREFILL"))
            delta = defaultdict(int)
            for row, (old, new) in paired:
                delta[row["group"]] += new["matched"] - old["matched"]
            pairs[baseline] = {
                "tasks": len(paired), "groups": len(delta),
                "positions": sum(r["positions"] for r, _ in paired), "net": sum(delta.values()),
                "wins": sum(x > 0 for x in delta.values()), "losses": sum(x < 0 for x in delta.values()),
                "ties": sum(x == 0 for x in delta.values()),
            }
        by_track[stratum] = {
            "assigned": len(panel), "common": len(shared),
            "positions": sum(row["positions"] for row, _ in shared),
            "valid_by_arm": {m: sum(get(row, track, m) is not None for row in panel) for m in METHODS},
            "totals": {m: dict(totals[m]) for m in METHODS},
            "metric_coverage": {m: dict(coverage[m]) for m in METHODS}, "prefill_vs": pairs,
        }
    return by_track


def main():
    settlement = RUN / "private/SETTLED.json"
    out = {"usage": settlement_status(), "fully_settled": settlement.exists()}
    if settlement.exists():
        rows = read(settlement)
        out["scores"] = {track: scores(rows, track) for track in TRACKS}
    print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
