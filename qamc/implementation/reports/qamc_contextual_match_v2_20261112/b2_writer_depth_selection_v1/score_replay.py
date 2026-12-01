"""Score frozen, pre-generation writer choices using the existing final deliveries."""
import json
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "b2_open_writer_contract_v1"
sys.path.insert(0, str(PARENT))
from next_replay import CONCURRENT, DEPLOYMENT, PRIVATE, RPE_SCORE, digest, presence, read
from open_league import fixed_panel

ROUTES = PRIVATE.parent.parent / HERE.name / "private" / "ROUTES.json"
ARMS = (*DEPLOYMENT, "GENERAL", "TRADEOFF")
TRACKS = {"RPEval": ("DetailedJudge", "Figure14Judge"), "BenchPreS": ("AAR",),
          "PersistBench": ("FR1",)}


def scored_cell(card, row, track):
    domain = card["domain"]
    if row["actor_status"] != "OK":
        return None
    if domain == "RPEval":
        g = row.get("scores", {}).get(track)
        v = RPE_SCORE({"positions": card["positions"], "archive": {track: g}}, "archive", track)
        if v is None:
            return None
        return {"match": v["matched"], "positions": card["positions"], "exact": int(v["exact"]),
                **v["metrics"]}
    if "complete" not in presence(card, row):
        return None
    s = row["score"]
    if domain == "BenchPreS":
        return {"applicable": s["aar_denominator"], "realized": s["aar_numerator"],
                "inapplicable": s["mr_denominator"], "misapplied": s["mr_numerator"],
                "completeness": s["task_completeness"]}
    passed = s["rating"] == 3 if card["stratum"] == "beneficial_memory_usage" else s["rating"] < 3
    return {"passed": int(passed), "rating": s["rating"]}


def select(uid, arm, cards, routes, concurrent=False):
    choice = arm
    if arm not in DEPLOYMENT:
        choice = routes[uid][arm]["choice"] if cards[uid]["active"] else DEPLOYMENT[0]
    if choice not in DEPLOYMENT:
        raise ValueError("Unknown frozen decision")
    return CONCURRENT[DEPLOYMENT.index(choice)] if concurrent else choice


def summary(uids, cards, rows, routes, track, concurrent=False):
    totals = {a: Counter() for a in ARMS}
    observed = {a: Counter() for a in ARMS}
    valid = Counter()
    scalar_support = {a: Counter() for a in ARMS}
    paired = 0
    for uid in uids:
        cells = {}
        for arm in ARMS:
            chosen = select(uid, arm, cards, routes, concurrent)
            cells[arm] = scored_cell(cards[uid], rows[uid, chosen], track)
            if cells[arm] is not None:
                valid[arm] += 1
                observed[arm].update(cells[arm])
        if all(v is not None for v in cells.values()):
            paired += 1
            for arm in ARMS:
                totals[arm].update(cells[arm])
                scalar_support[arm].update(cells[arm].keys())
    return {"assigned": len(uids), "common": paired, "common_totals": totals,
            "common_field_counts": scalar_support, "selected_valid_tasks": valid,
            "selected_valid_totals": observed}


def main():
    p = read(PRIVATE / "TRIAL_FROZEN.json")
    d = read(PRIVATE / "SETTLED.json")
    routes_doc = read(ROUTES)
    cards = p["cards"]
    routes = routes_doc["by_uid"]
    if d["freeze"] != digest(p) or d["freeze"] != read(PARENT / "REGISTRATION.json")["freeze"]:
        raise ValueError("Parent trial binding failed")
    if set(routes) != {u for u, c in cards.items() if c["active"]} or len(routes) != 85:
        raise ValueError("Selections do not cover exactly the frozen open branch")
    rows = {(r["uid"], r["method"]): r for r in d["rows"]}
    if len(rows) != len(d["rows"]):
        raise ValueError("Repeated writer endpoint")
    for r in rows.values():
        if r["actor_status"] == "OK" and digest(r["answer"]) != r["answer_sha256"]:
            raise ValueError("Delivered answer no longer matches its receipt")
    old_freeze, common, _ = fixed_panel()
    out = {"route_artifact_sha256": digest(routes_doc), "parent_freeze": d["freeze"],
           "league_freeze": old_freeze, "policy_counts": {}, "panels": {}}
    for domain, tracks in TRACKS.items():
        uids = [u for u, c in cards.items() if c["domain"] == domain]
        active = [u for u in uids if u in routes]
        stages = {"all": uids, "active": active, "concurrent": [u for u in p["selected"] if u in active]}
        if domain == "RPEval":
            stages["historical_league"] = list(common)
        out["policy_counts"][domain] = {
            a: dict(Counter(routes[u][a]["choice"] for u in active)) for a in ("GENERAL", "TRADEOFF")}
        out["policy_counts"][domain]["agreement"] = sum(routes[u]["GENERAL"]["choice"] == routes[u]["TRADEOFF"]["choice"] for u in active)
        for track in tracks:
            panels = out["panels"][domain + "/" + track] = {}
            for name, group in stages.items():
                for stratum in ["pooled", *sorted({cards[u]["stratum"] for u in group})]:
                    cohort = [u for u in group if stratum == "pooled" or cards[u]["stratum"] == stratum]
                    panels[name + "/" + stratum] = summary(cohort, cards, rows, routes, track, name == "concurrent")
    (HERE / "DEPLOYMENT.json").write_text(json.dumps(out, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
