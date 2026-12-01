"""Report the wide RPEval crossover from its settled, private records."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUN = ROOT / "runs" / HERE.parent.name / HERE.name
COMPARE = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))
read, score, pair, grade_status = (COMPARE[k] for k in ("read", "score", "pair", "grade_status"))
TRACKS = COMPARE["TRACKS"]
ARMS = ("NATIVE", "MEMGATE", "FULL")
PAIRS = (("MEMGATE", "NATIVE"), ("MEMGATE", "FULL"), ("FULL", "NATIVE"))
LEGACY = RUN.with_name("rpe_memgate_matched_actor_v1")
LEGACY_ARMS = {"NATIVE": "IPE_C", "MEMGATE": "MEMGATE_RP_ACTOR", "FULL": "RPR_PAPER_FULL"}


def score_table(rows):
    common = [r for r in rows if all(score(r, a, t) is not None for a in ARMS for t in TRACKS)]
    return {
        "assigned": {"tasks": len(rows), "positions": sum(r["positions"] for r in rows)},
        "all_arms_both_tracks": {
            "tasks": len(common), "positions": sum(r["positions"] for r in common),
            "groups": len({r["group"] for r in common}),
            "match": {t: {a: sum(score(r, a, t)["matched"] for r in common) for a in ARMS}
                      for t in TRACKS}},
        "pairwise": {f"{a}_vs_{b}": {t: pair(rows, t, a, b) for t in TRACKS} for a, b in PAIRS},
        "writer_status": {a: Counter(r["arms"][a]["actor"] for r in rows) for a in ARMS},
        "score_status": {t: {a: Counter(grade_status(r, a, t) for r in rows) for a in ARMS}
                         for t in TRACKS},
    }


def legacy_slice(rows, service):
    """Compare old and new within-arm gaps only on identical usable items."""
    old = {r["uid"]: r for r in read(LEGACY / "RESULTS.json")["rows"]}
    same_service = service == read(LEGACY / "EXECUTION.json")["service_reference_sha256"]
    cohorts = {name: [] for name in ("all", "A", "B", "C")}
    for row in rows:
        before = old[row["uid"]]
        if before["source_group"] != row["group"] or len(before["labels"]) != row["positions"]:
            raise ValueError("Legacy bank does not bind to the same task and positions")
        prior = {a: (before["scores"].get(source) or {}).get("grade") or {}
                 for a, source in LEGACY_ARMS.items()}
        legacy_row = {**row, "arms": {
            a: {"scores": {"DetailedJudge": {"status": "OK", **g}}} for a, g in prior.items()}}
        track = "DetailedJudge"
        if all(score(item, a, track) is not None for item in (legacy_row, row) for a in ARMS):
            for name in ("all", row["stratum"]):
                cohorts[name].append((legacy_row, row))
    return {"same_execution_service": same_service, "common_items": {name: {
        "tasks": len(items), "positions": sum(x["positions"] for x, _ in items),
        "groups": len({x["group"] for x, _ in items}),
        "legacy_match": {a: sum(score(x, a, "DetailedJudge")["matched"] for x, _ in items)
                         for a in ARMS},
        "figure17_match": {a: sum(score(y, a, "DetailedJudge")["matched"] for _, y in items)
                           for a in ARMS},
    } for name, items in cohorts.items()}}


def main():
    private = RUN / "private"
    settled = read(private / "SETTLED.json")
    rows = settled["rows"]
    panels = {"all": rows, **{label: [r for r in rows if r["stratum"] == label] for label in "ABC"},
              "open": [r for r in rows if r["history_open"]],
              "closed": [r for r in rows if not r["history_open"]]}
    requests = {}
    for stage in ("Writer", *TRACKS):
        ledger = [read(f) for f in (RUN / stage / "visible").glob("*/record.json")]
        usages = [(r.get("usage") or {}).get("total_tokens") for r in ledger]
        requests[stage] = {"physical": len(ledger), "status": Counter(r["status"] for r in ledger),
                           "reported_tokens": sum(n for n in usages if n is not None),
                           "unknown_usage": usages.count(None),
                           "retries": sum(r.get("automatic_retries", 0) for r in ledger)}
    print(json.dumps({"panels": {key: score_table(seq) for key, seq in panels.items()},
                      "legacy_same_items": legacy_slice(rows, read(private / "FROZEN.json")["service"]),
                      "dispatch": settled["dispatch"], "requests": requests}, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
