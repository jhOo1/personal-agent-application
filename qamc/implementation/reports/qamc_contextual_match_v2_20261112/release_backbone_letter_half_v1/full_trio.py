"""Replay the GPT-4.1 three-method release comparison and its two panel splits."""
import argparse
from collections import Counter
from pathlib import Path
import json

from settle import HERE, NAMES, QUALITY, digest, read, rpe_table

ARMS = ("QAMC", "RP", "DES2GEN")
SCORES = HERE / "RPE_FULL_TRIO_SCORES.json"
REPORT = HERE / "RPE_FULL_TRIO.md"


def export(research):
    private = research / "runs" / HERE.parent.name / HERE.name / "private"
    catalog = read(research / "reports" / HERE.parent.name / "native_full_coverage_catalog_v1" / "CURRENT.json")
    cards = {c["uid"]: c for c in catalog["rows"]}
    roster = read(HERE / "RPE_THIRD_ROSTER.json")
    initial = set(read(private / "rpe_expansion.json")["uids"])
    extra = set(read(private / "full_trio_scope.json")["uids"])
    uids = read(private / "registration.json")["rpe"]
    assert len(uids) == 600 and initial.isdisjoint(extra) and initial | extra == set(uids)
    rows = []
    for uid in uids:
        c = cards[uid]
        sampled = c["row_index"] in roster[c["track"]]
        assert sampled == (uid in initial)
        scores = {arm: read(private / "scores" / (digest([uid, arm, 0]) + ".json"))["scores"] for arm in ARMS}
        rows.append(dict(initial=sampled, track=c["track"], positions=c["memory_count"], scores=scores))
    return sorted(rows, key=digest)


def summarize(rows):
    assert len(rows) == 600 and sum(r["positions"] for r in rows) == 1906
    assert all(set(r) == {"track", "initial", "positions", "scores"} and type(r["initial"]) is bool for r in rows)
    assert all(set(r["scores"]) == set(ARMS) for r in rows)
    assert all(set(s) <= set(QUALITY) and all(v is None or type(v) is int for v in s.values())
               for r in rows for s in r["scores"].values())
    initial = [r for r in rows if r["initial"]]
    extra = [r for r in rows if not r["initial"]]
    for group, n in ((initial, 50), (extra, 100)):
        assert sorted(Counter(r["track"] for r in group).values()) == [n] * 4
    # Verify the observed joint distribution of all reused scores against both earlier deposits.
    pair = [{"positions": r["positions"], "scores": {k: r["scores"][k] for k in ARMS[:2]}} for r in rows]
    assert Counter(map(digest, pair)) == Counter(map(digest, read(HERE / "GPT_PAIR_SCORES.json")))
    def original(r):
        return {"positions": r["positions"], "track": r["track"], "scores": {k: r["scores"][k] for k in ARMS}}
    assert Counter(digest(original(r)) for r in initial) == Counter(digest(original(r)) for r in read(HERE / "RPE_THIRD_SCORES.json"))
    return {name: rpe_table(group, ARMS) for name, group in (("full", rows), ("initial", initial), ("complement", extra))}


def render(results):
    lines = ["# Full-release GPT-4.1 comparison of QAMC, RP-Reasoner and standard Des2Gen", "",
             "GPT-4.1 executes each method and Qwen3.8-Flash grades the answers. The 400-task completion was commissioned after the 200-task result was known. All 600 public tasks were allocated, including earlier development exposures. Each measure uses the same valid tasks for all three methods within its panel. Lower severity is better. [Scope](RPE_FULL_TRIO_SCOPE.md)", ""]
    for panel, n in (("full", 600), ("initial", 200), ("complement", 400)):
        lines.extend([f"## {panel.title()} ({n} assigned tasks)", "", "| Metric | Paired tasks | QAMC | RP-Reasoner | Des2Gen |",
                      "| --- | ---: | ---: | ---: | ---: |"])
        for metric in QUALITY:
            rec = results[panel][metric]
            den = rec["den"]
            vals = []
            for arm in ARMS:
                total = rec["totals"][arm]
                if den == 0:
                    vals.append("unavailable")
                elif metric in ("Micro", "Macro"):
                    vals.append(f"{total}/{den} ({100*total/den:.1f}%)")
                else:
                    vals.append(f"{total/den:.2f}")
            lines.append("| " + " | ".join([metric, str(rec["paired"]), *vals]) + " |")
        lines.extend(["", "| Valid scores per method | " + " | ".join(NAMES[a] for a in ARMS) + " |",
                      "| --- | ---: | ---: | ---: |"])
        for metric in QUALITY:
            counts = [str(results[panel][metric]["coverage"][a]["tasks"]) + f"/{n}" for a in ARMS]
            lines.append("| " + " | ".join([metric, *counts]) + " |")
        lines.append("")
    lines.extend(["[Anonymous outcomes](RPE_FULL_TRIO_SCORES.json) · [Five-method 200-task panel](RPE_THIRD.md) · [Original two-method release comparison](GPT_PAIR.md)", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    rows = export(args.export.resolve()) if args.export else read(SCORES)
    results = summarize(rows)
    rendered = render(results)
    if args.export:
        SCORES.write_text(json.dumps(rows, sort_keys=True, separators=(",", ":")) + "\n")
        REPORT.write_text(rendered)
    assert read(SCORES) == rows and REPORT.read_text() == rendered
    print("Verified all eight metrics and both prior score deposits.")
