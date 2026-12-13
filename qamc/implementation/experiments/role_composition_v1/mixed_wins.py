"""Check how many paired RPEval wins require a mixed profile, using counts only."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from zipfile import ZipFile

REPORTS = Path(__file__).resolve().parents[2] / "reports/qamc_contextual_match_v2_20261112"
VERSION = "0f8bce80a03e6b86426485264b14ae7de49cc8f9"


def roles(archive):
    bins = defaultdict(list)
    with ZipFile(archive) as release:
        for mode in ("explicit_preference", "implicit_preference"):
            name = f"RPEval-{VERSION}/benchmark_dataset/{mode}/multi_testset.json"
            records = json.loads(release.read(name))
            assert len(records) == 150
            for row in records:
                labels = row["intent_type"]
                assert len(row["persona"]) == len(labels)
                assert "A" in labels and set(labels) <= set("ABC")
                bins[mode + "/multi", len(labels)].append(set(labels) == {"A"})
    assert sum(map(sum, bins.values())) == 120
    return bins


def margins(bins, rows, comparator):
    deltas = defaultdict(list)
    for row in rows:
        if not row["track"].endswith("/multi"):
            continue
        scores = row["scores"]
        key = row["track"], row["positions"]
        # Keep missing rows as placeholders when assigning profile types.
        # Only the matched comparison contributes to the signed count.
        delta = None
        if all(score.get("Macro") is not None for score in scores.values()):
            assert all(score["Macro"] in (0, 1) for score in scores.values())
            delta = scores["QAMC"]["Macro"] - scores[comparator]["Macro"]
        deltas[key].append(delta)
    assert deltas.keys() == bins.keys()

    for key in sorted(bins):
        d = deltas[key]
        assert len(d) == len(bins[key])
        ignore = sum(bins[key])
        mixed = len(d) - ignore
        wins, losses = d.count(1), d.count(-1)
        wins_min = max(0, wins - ignore)
        losses_max = min(mixed, losses)
        # Independent check. Assign the smallest observed differences to mixed
        # profiles. Unmatched requests add no win or loss to the matched panel.
        worst = sorted(0 if x is None else x for x in d)[:mixed]
        assert wins_min == worst.count(1)
        assert wins_min - losses_max == sum(worst)
        yield key, (len(d), ignore, len(d) - d.count(None), wins, losses,
                    wins_min, losses_max, wins_min - losses_max)


def main(archive, detail):
    bins = roles(archive)
    q = json.loads((REPORTS / "rpeval_release_five_v1/ANONYMOUS.json").read_bytes())
    for r in q["rows"]:
        r["scores"] = dict(zip(q["arms"], r["scores"], strict=True))
    g = json.loads((REPORTS / "rpeval_gpt41_five_release_v1/SCORES.json").read_bytes())
    a = json.loads((REPORTS / "rpeval_qwen_release_components_v1/SCORES.json").read_bytes())
    print("Panel | assigned | all Ignore | matched | wins | losses | mixed wins min | mixed losses max | mixed net min")
    for name, rows, other in [("Qwen vs Des2Gen", q["rows"], "DES2GEN"),
                              ("GPT-4.1 vs Des2Gen", g, "DES2GEN"),
                              ("Qwen vs no veto", a, "ALLOW_READER_DENIAL"),
                              ("Qwen vs no projection", a, "WITHOUT_PROJECTION")]:
        groups = dict(margins(bins, rows, other))
        totals = [sum(col) for col in zip(*groups.values())]
        print(name, *totals, sep=" | ")
        if detail:
            for (track, count), values in groups.items():
                print(f"  {track} ({count})", *values, sep=" | ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Pinned public RPEval ZIP")
    parser.add_argument("--detail", action="store_true", help="Show all strata")
    args = parser.parse_args()
    main(args.archive, args.detail)
