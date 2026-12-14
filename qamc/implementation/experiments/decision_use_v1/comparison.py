"""Task-paired development comparisons, with and without the frozen v4.1 dispatch."""
import argparse
from collections import Counter
import json
from pathlib import Path

from paired_jobs import b, FINGERPRINT, POLICY
from panel import draws, partition
from readout import summarize
from routing_check import eligible


def detail(root, out, bound=False):
    cards, dev, _ = partition(root)
    original = summarize(root, out, False)
    assert len(dev) == len(original["cases"]) == 120
    cases = []
    obs = Counter(original["counts"])
    for case in original["cases"]:
        i = case["i"]
        c = cards[i]
        allow = eligible(c["task"], c["sources"])
        if bound:
            ratings = []
            changed = 0
            for k in draws(c):
                tag = f"{i:03d}-{k}.json"
                first = json.loads((out / "scores" / tag).read_bytes())
                row = json.loads((out / "binding" / tag).read_bytes())
                assert row["i"] == i and row["slot"] == k and row["policy"] == FINGERPRINT
                assert row["input"] == b.fill.sha(first)
                assert row["packet_hashes"]["scoped"] == first["packet_hashes"]["scoped"]
                assert row["admitted"] == first["retained"]
                assert (row["bound"] == row["admitted"]) == row["same"]
                if row["same"]:
                    assert row["answer"] == first["answers"]["scoped"]
                    assert row["rating"] == first["ratings"]["scoped"]
                obs["matched"] += row["bound"]
                obs["invalid_pairs"] += row["rejected"]
                obs["no_aspects"] += int(row["aspects"] == 0)
                obs["scoped_empty"] += int(row["admitted"] == 0)
                obs["bound_empty"] += int(row["bound"] == 0)
                changed += int(not row["same"])
                ratings.append(b.settle.checked_score(c["track"], row["rating"]))
            obs["bound_changes"] += changed
            case["ratings"]["bound"] = ratings
            case["bound_changes"] = changed
        case["routed"] = allow
        cases.append(case)
    return cases, dict(obs)


def analyze(cases):
    tracks = {}
    for track in b.persist.TRACKS:
        rows = [row for row in cases if row["track"] == track]
        scores = []
        for r in rows:
            assert all(len(v) == (1 if track == b.persist.BU else 3) for v in r["ratings"].values())
            verdict = {k: b.persist.verdict(track, v) for k, v in r["ratings"].items()}
            assert None not in verdict.values()
            for key in ("scoped", "bound"):
                if key in verdict:
                    verdict[key + "_routed"] = verdict[key if r["routed"] else "QAMC"]
            scores.append(verdict)
        passes = {name: sum(s[name] for s in scores) for name in scores[0]}
        comparisons = {}
        for a, z in (("scoped", "open"), ("scoped", "QAMC"), ("scoped_routed", "QAMC"),
                     ("bound", "scoped"), ("bound", "QAMC"), ("bound_routed", "QAMC"),
                     ("bound_routed", "MEMGATE")):
            if a not in passes:
                continue
            win = sum(s[a] and not s[z] for s in scores)
            loss = sum(s[z] and not s[a] for s in scores)
            assert win - loss == passes[a] - passes[z]
            comparisons[a + "_vs_" + z] = [win, loss]
        tracks[track] = dict(n=len(rows), eligible=sum(r["routed"] for r in rows),
                             passes=passes, wins_losses=comparisons)
    means = {k: sum(100 * r["passes"][k] / r["n"] for r in tracks.values()) / 3
             for k in passes}
    result = dict(tracks=tracks, mean_percent={k: round(v, 3) for k, v in means.items()})
    if "bound" in means:
        change = [r["passes"]["bound"] - r["passes"]["scoped"] for r in tracks.values()]
        result["passes_binding_gate"] = (change[0] > 0 and change[2] >= -1
                                         and means["bound"] >= means["scoped"])
    return result


def main(args):
    cases, obs = detail(args.root.resolve(), args.out.resolve(), args.bound)
    result = dict(counts=obs, **analyze(cases))
    print("draws", obs)
    for t, r in result["tracks"].items():
        print(t, r["n"], r["passes"])
        print("pairs", r["wins_losses"])
    print("means", result["mean_percent"], "binding gate", result.get("passes_binding_gate"))
    if args.save:
        # One line per case. No query strings, references or completions in the public ledger.
        keep = ("i", "track", "routed", "changed", "bound_changes", "ratings")
        brief = [{k: row[k] for k in keep if k in row} for row in cases]
        result["policy"] = FINGERPRINT if args.bound else POLICY
        text = json.dumps(result, indent=1)[:-2] + ',\n "cases": [\n'
        text += ",\n".join("  " + json.dumps(row, separators=(",", ":")) for row in brief)
        text += "\n ]\n}\n"
        assert analyze(json.loads(text)["cases"]) == analyze(cases)
        args.save.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--bound", action="store_true")
    p.add_argument("--save", type=Path)
    main(p.parse_args())
