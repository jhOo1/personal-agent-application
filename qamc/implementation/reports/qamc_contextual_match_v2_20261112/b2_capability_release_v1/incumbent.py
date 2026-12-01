"""Compare with the settled three-operation B2 on the enrolled roots without running any model."""
import argparse
from collections import Counter
import json
from combined import measured_rows
from summarize_release import ALL, BASE, PRIVATE, READ, TRACKS, cells_for, metrics, verified_rows

INCUMBENT = "B2_THREE_OPERATIONS"


def compare_incumbent(pin, original_rows, include_release):
    wide_cards, composed = measured_rows()
    rows = dict(original_rows)
    assignments = Counter()
    for uid, card in pin["cards"].items():
        if wide_cards[uid]["group"] != card["group"] or composed[uid, "ORIGINAL"] != rows[uid, BASE]:
            raise ValueError("The registered original is not the three-operation system's starting point")
        row = rows[uid, INCUMBENT] = composed[uid, "MASK"]
        assignments[card["domain"], row.get("answer_sha256") != rows[uid, BASE].get("answer_sha256")] += 1
    arms = (*ALL, INCUMBENT) if include_release else (BASE, INCUMBENT)
    summary = {}
    for domain, track in (("RPEval", TRACKS[0]), ("RPEval", TRACKS[1]), ("BenchPreS", "AAR"),
                          ("PersistBench", "first_draw")):
        cards = [c for c in pin["cards"].values() if c["domain"] == domain]
        cells, _, caps = cells_for(cards, rows, domain, track, arms)
        summary[domain+"/"+track] = {}
        for stratum in ("ALL", *sorted({c["stratum"] for c in cards})):
            cohort = [c for c in cards if stratum == "ALL" or c["stratum"] == stratum]
            summary[domain+"/"+track][stratum] = {
                "common": metrics.common(cohort, cells, arms),
                "vs_incumbent": {a:metrics.compare(cohort, cells, caps, a, INCUMBENT) for a in arms if a != INCUMBENT},
            }
    return {"scope": "Secondary comparison of fixed measured paths on the 30 enrolled roots",
            "incumbent_delivery_changed_vs_original": {domain:assignments[domain,True]
                                                       for domain in sorted({c["domain"] for c in pin["cards"].values()})},
            "grades": summary}


if __name__ == "__main__":
    from trial_release import archived_rows
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check","read"))
    mode = parser.parse_args().mode
    pin = READ(PRIVATE/"TRIAL_FROZEN.json")
    if mode == "check":
        archive = archived_rows()
        rows = {(u,BASE):archive[u] for u in pin["cards"]}
    else:
        rows, _ = verified_rows(pin,READ(PRIVATE/"SETTLED.json"))
    print(json.dumps(compare_incumbent(pin,rows,mode == "read"),indent=2,sort_keys=True))
