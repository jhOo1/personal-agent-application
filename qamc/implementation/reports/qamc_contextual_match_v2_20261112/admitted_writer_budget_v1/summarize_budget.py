"""Read-only evaluation of the budgeted writer and its complete admission policy."""
import json
from collections import Counter
from statistics import median

from budget_trial import ARMS, PRIVATE, READ, ROOT, WIDE, WIDE_PRIVATE, prepare, sha
from wide_summary import metrics, paired_source_robustness, rpe_cells


BASELINES = ("PREVIOUS", "NATIVE", "RPR_PAPER_FULL", "MEMGATE", "FULL")


def aggregate_cell(grade, positions, method, track):
    record = {"positions": positions, "arms": {method: {"scores": {track: grade}}}}
    parsed = metrics.RPE_METRICS["score"](record, method, track)
    if parsed is None:
        return None
    return dict(primary=parsed["matched"], positions=positions,
                full_match=int(parsed["exact"]), **parsed["metrics"])


def main():
    pin = READ(PRIVATE / "FROZEN.json")
    if prepare() != pin:
        raise ValueError("Frozen writer version or shared evidence changed")
    new = READ(PRIVATE / "SETTLED.json")
    fresh = {row["uid"]: row for row in new["rows"]}
    if fresh.keys() != pin["jobs"].keys() or len(fresh) != len(new["rows"]):
        raise ValueError("Budgeted assignment drift")
    for uid, row in fresh.items():
        if row["actor_request_sha256"] != sha(pin["jobs"][uid]):
            raise ValueError("Request digest drift")
        if row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]:
            raise ValueError("Answer digest drift")

    dev = READ(WIDE_PRIVATE / "FROZEN.json")
    old = READ(ROOT / "ipe_admitted_generalist_v1/private/FROZEN.json")["selected"]
    cards = [dev["cards"][uid] for uid in old]
    caps = {card["uid"]: card["positions"] for card in cards}
    rows = {}
    for wave in dev["waves"]:
        if wave.startswith("development"):
            archive = READ(WIDE / wave / "private/SETTLED.json")
            rows.update({(r["uid"], r["method"]): r for r in archive["rows"] if r["uid"] in old})

    subsets = {"all": cards, "active": [card for card in cards if card["uid"] in fresh]}
    for card in cards:
        subsets.setdefault(card["stratum"], []).append(card)
    external = READ(ROOT / "admission_rp_reference_v1/private/SETTLED.json")
    results = {}
    for track in metrics.RPE_METRICS["TRACKS"]:
        cells = rpe_cells(cards, rows, track)
        for card in cards:
            uid, n = card["uid"], card["positions"]
            active = old[uid] == "G_SHORT" and bool(rows[uid, ARMS[0]]["visible_ids"])
            if active != (uid in fresh):
                raise ValueError("Different prior endpoint")
            cells[uid, "PREVIOUS"] = cells[uid, "G_SHORT" if active else "NATIVE"]
            cells[uid, "CANDIDATE"] = cells[uid, "PREVIOUS"]
            if active:
                grade = fresh[uid].get("scores", {}).get(track)
                cells[uid, "CANDIDATE"] = aggregate_cell(grade, n, "CANDIDATE", track)
            rp = external[track]["cells"][uid]
            cells[uid, "RPR_PAPER_FULL"] = aggregate_cell(rp, n, "RPR_PAPER_FULL", track)

        for name, subset in subsets.items():
            results[f"{track}/{name}"] = {
                "pairs": {arm: metrics.compare(subset, cells, caps, "CANDIDATE", arm) for arm in BASELINES},
                "source": paired_source_robustness(subset, cells, "CANDIDATE", "PREVIOUS"),
                "common": metrics.common(subset, cells, ("CANDIDATE", *BASELINES)),
            }

    blind = READ(ROOT / "admitted_action_evidence_v1/private/FROZEN.json")["cards"]
    lengths = []
    for uid, row in fresh.items():
        slot = blind[uid]["slots"]["G_SHORT"]
        if row["actor_status"] == "OK" and slot:
            lengths.append((len(blind[uid]["answers"][slot]), len(row["answer"])))
    ledger = new["ledger"]
    print(json.dumps({
        "results": results,
        "length": {"pairs": len(lengths), "previous_median": median(x for x, _ in lengths),
                   "new_median": median(y for _, y in lengths), "shorter": sum(x > y for x, y in lengths)},
        "generation": Counter(r["actor_status"] for r in fresh.values()), "dispatch": new["dispatch"],
        "requests": Counter(r["status"] for r in ledger),
        "reported_tokens": sum((r.get("usage") or {}).get("total_tokens", 0) for r in ledger),
        "unknown_usage": sum("total_tokens" not in (r.get("usage") or {}) for r in ledger),
    }, indent=2))


if __name__ == "__main__":
    main()
