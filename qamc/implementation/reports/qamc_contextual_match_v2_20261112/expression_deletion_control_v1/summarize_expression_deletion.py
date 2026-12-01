"""Reconcile the full original roster and separate the active DROP effect."""
from collections import Counter
import json

import summarize_extension as metrics
import trial_expression_boundary as parent
from test_expression_deletion import DROP, ISOLATED, PRIVATE, RUN
from wide_development import ARMS as WIDE_ARMS
from wide_development import PRIVATE as WIDE_PRIVATE, READ, ROOT, RUN as WIDE_RUN, sha
from wide_summary import current_transfer_cells, native_cells, paired_source_robustness


ORIGINAL = "ORIGINAL"
EXPOSED = "EXPOSED"
POLICIES = (ORIGINAL, EXPOSED, ISOLATED, DROP)


def indexed_rows(data, expected):
    rows = {(r["uid"], r["method"]): r for r in data["rows"]}
    if rows.keys() != expected or len(rows) != len(data["rows"]):
        raise ValueError("Unexpected or duplicated settled result")
    return rows


def assignment(wide, scope, original_rows, new_rows):
    for uid, card in wide.items():
        old = original_rows[uid]
        yield card, {
            ORIGINAL: old,
            EXPOSED: scope.get((uid, EXPOSED), old),
            ISOLATED: scope.get((uid, ISOLATED), old),
            DROP: new_rows.get((uid, DROP), scope.get((uid, ISOLATED), old)),
        }


def rpe_cells(cards, answers, track):
    references = {row["uid"]: row for row in READ(
        ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]}
    cells = {}
    for uid, card in cards.items():
        ref = references[uid]
        if (ref["positions"], ref["group"]) != (card["positions"], card["group"]):
            raise ValueError("RPEval grouping or denominator changed")
        scored_arms = {**ref["arms"], **{
            arm: {"scores": {track: response.get("scores", {}).get(track)}}
            for arm, response in answers[uid].items()}}
        source = {"arms": scored_arms, "positions": card["positions"]}
        for arm in (*POLICIES, *metrics.RPE_BASES):
            score = metrics.RPE_METRICS["score"](source, arm, track)
            cells[uid, arm] = ({"primary": score["matched"], "positions": card["positions"],
                                "full_match": int(score["exact"]), **score["metrics"]} if score else None)
    return cells


def transfer_cells(cards, answers, domain):
    wide_arm = WIDE_ARMS[0]
    old = {(uid, wide_arm): answers[uid][ORIGINAL] for uid in cards}
    references = native_cells(domain, list(cards.values()), old)
    cells = {(uid, ORIGINAL if arm == wide_arm else arm): grade
             for (uid, arm), grade in references.items()}
    for arm in (EXPOSED, ISOLATED, DROP):
        current = {(uid, wide_arm): answers[uid][arm] for uid in cards}
        cells.update({(uid, arm): grade for (uid, _), grade in
                      current_transfer_cells(domain, cards.keys(), current).items()})
    return cells


def score_checks(all_cards, outputs, has_isolation, has_operations):
    answers = {c["uid"]: rows for c, rows in outputs}
    results = {}
    for domain in ("RPEval", "BenchPreS", "PersistBench"):
        cards = {c["uid"]: c for c in all_cards.values() if c["domain"] == domain}
        if domain == "RPEval":
            ref = metrics.RPE_BASES[0]
            tracks = {track: rpe_cells(cards, answers, track) for track in metrics.RPE_METRICS["TRACKS"]}
        else:
            ref = (metrics.BENCH_BASES if domain == "BenchPreS" else metrics.PERSIST_BASES)[0]
            tracks = {"primary": transfer_cells(cards, answers, domain)}
        scopes = {"assigned": list(cards.values()),
                  "isolatable": [c for uid, c in cards.items() if uid in has_isolation],
                  "nonempty_operations": [c for uid, c in cards.items() if uid in has_operations]}
        for stratum in sorted({c["stratum"] for c in cards.values()}):
            scopes[stratum] = [c for c in cards.values() if c["stratum"] == stratum]
        results[domain] = {}
        for t, cells in tracks.items():
            caps = {uid: cells[uid, ref]["positions"] for uid in cards}
            comparisons = ((ISOLATED, EXPOSED), (ISOLATED, DROP), (DROP, ORIGINAL),
                           (ISOLATED, ORIGINAL), (ISOLATED, ref), (DROP, ref))
            results[domain][t] = {name: {
                "common": metrics.common(subset, cells, (*POLICIES, ref)),
                "pairs": {f"{a}_vs_{b}": {**metrics.compare(subset, cells, caps, a, b),
                                           "source_robustness": paired_source_robustness(subset, cells, a, b)}
                          for a, b in comparisons},
            } for name, subset in scopes.items() if subset}
    return results


def main():
    wide = READ(WIDE_PRIVATE / "FROZEN.json")
    scope = READ(parent.PRIVATE / "FROZEN.json")
    deletion = READ(PRIVATE / "FROZEN.json")
    if sha(wide) != scope["parent"] or sha(scope) != deletion["parent"]:
        raise ValueError("Results refer to a different assignment")
    scope_rows = indexed_rows(READ(parent.PRIVATE / "SETTLED.json"),
                              {(uid, arm) for uid in scope["cards"] for arm in parent.ARMS})
    for uid, card in deletion["cards"].items():
        if scope_rows[uid, ISOLATED]["actor_request_sha256"] != card["isolation_sha256"]:
            raise ValueError("Settled isolated Actor is different from the verified reference")
    settled = READ(PRIVATE / "SETTLED.json")
    drop_rows = indexed_rows(settled, {(uid, DROP) for uid in deletion["cards"]})
    all_cards, original_rows = {}, {}
    for wave in scope["provenance"]:
        previous = READ(WIDE_RUN / wave / "private/SETTLED.json")
        if sha(previous) != scope["provenance"][wave]:
            raise ValueError("Original wide-wave answers changed")
        for row in previous["rows"]:
            uid = row["uid"]
            card = wide["cards"][uid]
            authoritative_arm = WIDE_ARMS[1] if card["domain"] == "RPEval" else WIDE_ARMS[0]
            if row["method"] == authoritative_arm:
                if card["partition"] != "development" or uid in original_rows:
                    raise ValueError("Duplicate or reserved roster member")
                original_rows[uid] = row
                all_cards[uid] = card
    outputs = list(assignment(all_cards, scope_rows, original_rows, drop_rows))
    multiplicity = Counter((r["benchmark"], r["actor_status"]) for r in drop_rows.values())
    print(json.dumps({
        "assignment": Counter(c["domain"] for c in all_cards.values()),
        "no_redispatch": deletion["reused"],
        "new_actor_status": [[*key, count] for key, count in sorted(multiplicity.items())],
        "new_dispatch": settled["dispatch"],
        "scores": score_checks(all_cards, outputs, scope["cards"].keys(), deletion["cards"].keys()),
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
