"""Identify what aggregate native Match numerators imply about author A/B/C positions."""
from collections import Counter
from itertools import combinations
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
TRACKS = ("DetailedJudge", "Figure14Judge")
CANDIDATE = "CONSENSUS_EMPTY_NATIVE"


def feasible_matches(total, selected, matches):
    if not (0 <= selected <= total and 0 <= matches <= total):
        raise ValueError("Invalid score margin")
    return max(0, matches - (total - selected)), min(matches, selected)


def verify_formula():
    for n in range(1, 9):
        for selected in range(n + 1):
            for count in range(n + 1):
                observed = [sum(pos < selected for pos in choice)
                            for choice in combinations(range(n), count)]
                assert feasible_matches(n, selected, count) == (min(observed), max(observed))


def analyze(paired, track, labels):
    lo = hi = exact = informative = total = 0
    for item in paired:
        selected = sum(item["labels"][c] for c in labels)
        if not selected:
            continue
        informative += 1
        total += selected
        left, right = item[track]
        a, b = feasible_matches(item["n"], selected, left)
        c, d = feasible_matches(item["n"], selected, right)
        if item["shared"]:
            assert left == right
            lower = upper = 0
        else:
            lower, upper = a - d, b - c
        lo += lower
        hi += upper
        exact += lower == upper
    return {"positions": total, "eligible_tasks": informative, "delta_identified_tasks": exact,
            "net_match_range": [lo, hi]}


def main():
    if not os.getenv("QAMC_POSITION_BOUNDS"):
        shell = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
        marker = 'script="$1/released_comparison.py"'
        assert shell.read_text().count(marker) == 1
        os.environ["QAMC_POSITION_BOUNDS"] = str(Path(__file__).resolve())
        os.execvp("bash", ["bash", "-c", shell.read_text().replace(marker, 'script="$QAMC_POSITION_BOUNDS"'), str(shell)])
    policy = run_path(str(HERE / "replay.py"))
    s = policy["s"]
    sys.addaudithook(s.offline)
    pin, _, cards, rows, _ = policy["materialize"]()
    from arbitration import author_targets
    from opponents import references
    rpe = {u: card for u, card in cards.items() if card["domain"] == "RPEval"}
    rp, _ = references(rpe, pin["service"])
    external = s.read(HERE / "EXTERNAL.json")["RPEval"]["candidate_opponent_pairs"]
    out = {}
    for arm in ("RPR_PAPER_FULL", policy["BASE"]):
        paired = []
        for uid, card in rpe.items():
            candidate = rows[uid, CANDIDATE]
            labels = author_targets(card)
            n = card["positions"]
            assert len(labels) == n and set(labels.values()) <= set("ABC")
            shared = arm == policy["BASE"] and rows[uid, arm] is candidate
            item = {"n": n, "labels": Counter(labels.values()), "shared": shared}
            for t in TRACKS:
                left = s.native(card, candidate, t)
                right = rp[t].get((uid, arm)) if arm == "RPR_PAPER_FULL" else s.native(card, rows[uid, arm], t)
                if left is None or right is None:
                    break
                assert left["positions"] == right["positions"] == n
                item[t] = (left["primary"], right["primary"])
            else:
                paired.append(item)
        common = external[arm]["common_across_tracks"]
        assert len(paired) == common["tasks"]
        tracks = {}
        for t in TRACKS:
            scores = common["scores"][t]
            assert [sum(i[t][k] for i in paired) for k in range(2)] == [
                scores[a]["Match"][0] for a in (CANDIDATE, arm)]
            tracks[t] = {labels: analyze(paired, t, labels) for labels in ("A", "B", "C", "BC", "ABC")}
            full = tracks[t]["ABC"]["net_match_range"]
            assert full[0] == full[1] == scores[CANDIDATE]["Match"][0] - scores[arm]["Match"][0]
        out[arm] = {"assigned": len(rpe), "paired": len(paired), "inherited_rows": sum(i["shared"] for i in paired),
                    "tracks": tracks}
    return out


if __name__ == "__main__":
    verify_formula()
    print(json.dumps(main(), indent=2, sort_keys=True))
