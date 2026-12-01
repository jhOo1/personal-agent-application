"""Settle paired estimates on the frozen expression experiment without API calls."""
from collections import Counter
import json

import summarize_extension as metrics
from trial_expression_boundary import ARMS, PRIVATE, READ, ROOT
from wide_development import ARMS as WIDE_ARMS
from wide_summary import current_transfer_cells, native_cells, paired_source_robustness


BASE = "ORIGINAL"


def rpe_cells(cards, live, track):
    past = {r["uid"]: r for r in READ(ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]}
    result = {}
    for uid, c in cards.items():
        saved = past[uid]
        if saved["positions"] != c["positions"] or saved["group"] != c["group"]:
            raise ValueError("RPEval reference denominator or source grouping changed")
        local = {a: {"scores": {track: live[uid, a].get("scores", {}).get(track)}} for a in (*ARMS, BASE)}
        scope = {"arms": {**saved["arms"], **local}, "positions": c["positions"]}
        for arm in (*ARMS, BASE, *metrics.RPE_BASES):
            score = metrics.RPE_METRICS["score"](scope, arm, track)
            result[uid, arm] = ({"primary": score["matched"], "positions": c["positions"],
                                 "full_match": int(score["exact"]), **score["metrics"]} if score else None)
    return result


def transfer_cells(cards, live, domain):
    original = {(uid, WIDE_ARMS[0]): live[uid, BASE] for uid in cards}
    reference = native_cells(domain, list(cards.values()), original)
    result = {(uid, BASE if arm == WIDE_ARMS[0] else arm): score
              for (uid, arm), score in reference.items()}
    for arm in ARMS:
        current = {(uid, WIDE_ARMS[0]): live[uid, arm] for uid in cards}
        result.update({(uid, arm): value for (uid, _), value in
                       current_transfer_cells(domain, cards.keys(), current).items()})
    return result


def compare(subset, arms, cells, caps):
    pairs = [(ARMS[1], ARMS[0]), (ARMS[1], BASE), (ARMS[0], BASE)]
    pairs.extend((a, b) for a in (*ARMS, BASE) for b in arms)
    return {"common_original_and_incumbent": metrics.common(subset, cells, (*ARMS, BASE, arms[0])),
            "pairs": {f"{a}_vs_{b}": {**metrics.compare(subset, cells, caps, a, b),
                                     "source_robustness": paired_source_robustness(subset, cells, a, b)}
                      for a, b in pairs}}


def main():
    frozen = READ(PRIVATE / "FROZEN.json")
    settled = READ(PRIVATE / "SETTLED.json")
    operations = READ(PRIVATE / "SELECTIONS.json")
    all_cards = frozen["cards"]
    live = {(r["uid"], r["method"]): r for r in settled["rows"]}
    expected = {(uid, a) for uid in all_cards for a in ARMS}
    if live.keys() != expected or len(live) != len(settled["rows"]):
        raise ValueError("Unexpected or duplicated settled cells")
    live.update({(uid, BASE): c["baseline"] for uid, c in all_cards.items()})
    results = {}
    for domain in ("RPEval", "BenchPreS", "PersistBench"):
        cards = {uid: c for uid, c in all_cards.items() if c["domain"] == domain}
        if domain == "RPEval":
            tracks = {track: (rpe_cells(cards, live, track), metrics.RPE_BASES)
                      for track in metrics.RPE_METRICS["TRACKS"]}
        else:
            refs = metrics.BENCH_BASES if domain == "BenchPreS" else metrics.PERSIST_BASES
            tracks = {"primary": (transfer_cells(cards, live, domain), refs)}
        scopes = {"all": list(cards.values())}
        for value in sorted({c["stratum"] for c in cards.values()}):
            scopes[value] = [c for c in cards.values() if c["stratum"] == value]
        results[domain] = {}
        for track, (table, refs) in tracks.items():
            caps = {uid: table[uid, refs[0]]["positions"] for uid in cards}
            results[domain][track] = {name: compare(rows, refs, table, caps)
                                      for name, rows in scopes.items()}
    print(json.dumps({"results": results, "coverage": frozen["coverage"],
                      "selectors": Counter(r["status"] for r in operations.values()),
                      "operations": Counter(op for r in operations.values() for op in r.get("operations", [])),
                      "requests": settled["dispatch"]}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
