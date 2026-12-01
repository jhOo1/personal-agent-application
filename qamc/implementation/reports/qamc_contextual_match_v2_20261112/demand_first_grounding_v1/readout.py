"""Summarize complete Grounding blocks using the original matched score definitions."""
import argparse
from collections import Counter
import json

import summarize_extension as metrics
from trial import ARMS, BASE, BASE_PRIVATE, BASE_RUN, HERE, READ, ROOT, sha
from wide_summary import current_transfer_cells, native_cells, paired_source_robustness


def collect(parts):
    broad = READ(BASE_PRIVATE / "FROZEN.json")
    cards, decisions, live = {}, {}, {}
    for part in parts:
        directory = ROOT / HERE.name / part / "private"
        plan = READ(directory / "FROZEN.json")
        if plan["parent"] != sha(broad):
            raise ValueError("Parent freeze changed")
        output = READ(directory / "SETTLED.json")
        generated = {(r["uid"], r["method"]): r for r in output["rows"]}
        if (len(generated) != len(output["rows"])
                or generated.keys() != {(u, a) for u in plan["cards"] for a in ARMS}):
            raise ValueError("Unexpected four-arm coverage")
        decisions.update(READ(directory / "DECISIONS.json")["arms"])
        for wave, digest in plan["waves"].items():
            archived = READ(BASE_RUN / wave / "private/SETTLED.json")
            if sha(archived) != digest:
                raise ValueError("Changed baseline settlement")
            baseline = {(r["uid"], r["method"]): r for r in archived["rows"]}
            for uid in broad["waves"][wave]:
                c = broad["cards"][uid]
                if uid in cards or c["partition"] != "development":
                    raise ValueError("Non-development or overlapping assignment")
                cards[uid] = {**c, **plan["coverage"][uid]}
                orig = baseline[uid, BASE[1] if c["domain"] == "RPEval" else BASE[0]]
                live[uid, "ORIGINAL"] = orig
                for arm in ARMS:
                    row = generated.get((uid, arm), orig)
                    if row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]:
                        raise ValueError("Answer digest changed")
                    live[uid, arm] = row
    return cards, decisions, live


def rpe_cells(cards, live, track):
    old = {r["uid"]: r for r in READ(ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]}
    cells = {}
    for uid, c in cards.items():
        ref = old[uid]
        if (ref["positions"], ref["group"]) != (c["positions"], c["group"]):
            raise ValueError("Different RPEval reference")
        states = {**ref["arms"], **{a: {"scores": {track: live[uid, a].get("scores", {}).get(track)}}
                                  for a in (*ARMS, "ORIGINAL")}}
        for arm in (*ARMS, "ORIGINAL", "NATIVE", "MEMGATE", "FULL"):
            m = metrics.RPE_METRICS["score"]({"arms": states, "positions": c["positions"]}, arm, track)
            cells[uid, arm] = ({"primary": m["matched"], "positions": c["positions"],
                                "full_match": int(m["exact"]), **m["metrics"]} if m else None)
    return cells


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", nargs="+")
    cards, decisions, live = collect(parser.parse_args().parts)
    results = {}
    for domain in ("RPEval", "BenchPreS", "PersistBench"):
        chosen = {u: c for u, c in cards.items() if c["domain"] == domain}
        if not chosen:
            continue
        if domain == "RPEval":
            tracks = {t: rpe_cells(chosen, live, t) for t in metrics.RPE_METRICS["TRACKS"]}
            refs = ("NATIVE", "MEMGATE", "FULL")
        else:
            original = {(u, BASE[0]): live[u, "ORIGINAL"] for u in chosen}
            cells = {(u, "ORIGINAL" if arm == BASE[0] else arm): val for (u, arm), val in
                     native_cells(domain, list(chosen.values()), original).items()}
            for arm in ARMS:
                method = {(u, BASE[0]): live[u, arm] for u in chosen}
                cells.update({(u, arm): v for (u, _), v in current_transfer_cells(domain, chosen, method).items()})
            tracks = {"first_draw": cells}
            refs = ("STRONG_GATE",) if domain == "BenchPreS" else ("SELECTED", "RUBRIC")
        subsets = {"all": list(chosen.values()), "trigger": [c for c in chosen.values() if c["uid"] in decisions]}
        for s in sorted({c["stratum"] for c in chosen.values()}):
            subsets[s] = [c for c in chosen.values() if c["stratum"] == s]
        for track, cells in tracks.items():
            caps = {u: cells[u, refs[0]]["positions"] for u in chosen}
            for s, subset in subsets.items():
                if not subset:
                    continue
                results["/".join((domain, track, s))] = {
                    "common": metrics.common(subset, cells, (*ARMS, "ORIGINAL", refs[0])),
                    "candidate_pairs": {a: metrics.compare(subset, cells, caps, "BOUND", a)
                                        for a in ("RAW", "DROP", "FREE", "ORIGINAL", *refs)},
                    "source_effect_vs_free": paired_source_robustness(subset, cells, "BOUND", "FREE")}
    print(json.dumps({"assigned": len(cards), "triggered": len(decisions),
                      "eligibility": Counter(c["reason"] for c in cards.values()),
                      "stage_status": {a: Counter(r[a]["decision"] for r in decisions.values()) for a in ARMS},
                      "results": results}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
