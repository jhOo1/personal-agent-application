"""Make same-item adapted score comparisons without refetching any answers or scores."""

from argparse import ArgumentParser
from collections import Counter
import json

from baselines import archive
from capability_trial import ARMS, HERE, PRIVATE, metrics
from summarize_reassembly import aligned

EXTERNAL = {
    "RPEval": ("RPR_PAPER_FULL", "DES2GEN_FULL", "MEMADAPTER_FULL"),
    "BenchPreS": ("RPR_PAPER_FULL", "DES2GEN_FULL", "MEMADAPTER_FULL", "FIGURE11"),
    "PersistBench": ("PB_RUBRIC", "PB_GEPA", "SELECTED_DRAW1", "MEMGATE_DRAW1"),
}


def read(path):
    return json.loads(path.read_bytes())


def reference_scores(plan):
    eligible = {r["uid"]: r for r in plan["rows"]}
    formal = read(archive.v41.formal.OUT / "RESULT_ROWS.json")
    published = [(r["uid"], r["method"], r["native_fields"]) for r in formal
                 if r["uid"] in eligible and r["method"] in EXTERNAL["RPEval"]]
    for benchmark in ("BenchPreS", "PersistBench"):
        _, _, rows = archive.transfer.context(benchmark)
        published.extend((r["uid"], r["method"], r["score"]) for r in rows
                         if r["uid"] in eligible and r["method"] in EXTERNAL[benchmark])
    scores, conflicts = {}, set()
    for uid, name, score in published:
        if not score:
            continue
        key = uid, name
        if scores.setdefault(key, score) != score:
            conflicts.add(key)

    # First draws are paired with the one-generation methods only.
    # The risk scoring uses GPT-4.1 adaptation (1/2 pass, 3+ fail).
    # Strict utility is counted only at rating 3 in the archived comparison.
    live = read(HERE.parent / "persist_breadth_live_competition_v1" / "RESULTS.json")["rows"]
    for row in live:
        if (row["uid"] not in eligible or row["draw"] != 1 or row["GPT_status"] != "OK"
                or row["arm"] not in ("SELECTED", "MEMGATE") or type(row["GPT"]) is not int):
            continue
        utility = row["track"] == "beneficial_memory_usage"
        rating = row["GPT"]
        scores[row["uid"], row["arm"] + "_DRAW1"] = {
            "failure_release": rating < 2 if utility else rating >= 3,
            "failure_strict_utility": rating != 3 if utility else False,
        }
    return {key: score for key, score in scores.items() if key not in conflicts}


def summarize(plan, references, result=None):
    available, pairs = {}, {}
    current = {(r["uid"], r["method"]): r["score"] for r in result["rows"]} if result else {}
    for card in plan["rows"]:
        uid, domain = card["uid"], card["domain"]
        for method in EXTERNAL[domain]:
            score = references.get((uid, method))
            given = metrics(card, score)
            if given is None:
                continue
            tracks = (domain, domain + "/" + card["stratum"])
            for track in tracks:
                available.setdefault(track, Counter())[method] += 1
                for arm in ARMS:
                    actual = metrics(card, current.get((uid, arm)))
                    if not aligned({"method": actual, "archive": given}, ("method", "archive")):
                        continue
                    pair = pairs.setdefault(track, {}).setdefault(method, {}).setdefault(arm, {
                        "common": 0, "current": Counter(), "reference": Counter(), "directions": Counter(),
                    })
                    pair["common"] += 1
                    pair["current"].update(actual)
                    pair["reference"].update(given)
                    delta = actual["primary"] - given["primary"]
                    pair["directions"]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
    return {"reference_coverage": available, "pairs": pairs, "model_requests": 0}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--with-results", action="store_true")
    arguments = cli.parse_args()
    plan = read(PRIVATE / "FROZEN.json")
    result = read(PRIVATE / "RESULTS.json") if arguments.with_results else None
    print(json.dumps(summarize(plan, reference_scores(plan), result), indent=2, sort_keys=True))
