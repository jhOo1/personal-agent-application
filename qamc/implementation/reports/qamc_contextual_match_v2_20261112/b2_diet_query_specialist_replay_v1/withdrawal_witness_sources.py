"""Count distinct sources and control overlaps among first-draw KEEP-only witnesses."""
from collections import Counter
import json

from all_pair_transfer import rows, verdict
from withdrawal_shared import compare


def key(row):
    return row["task"], row["ignore"], row["applicable"]


def summarize():
    draws = {}
    compare(draws)
    controls = {key(r): r for r in rows("ALL_PAIR_FIXED_CONTROLS.json")["pairs"]}
    first = rows("GAIN_TRANSFER_RESULTS.json")["rows"]
    repeats = rows("REPEAT_TRANSFER_RESULTS.json")["rows"]
    repeat_keep = {}
    for r, second in zip(first, repeats, strict=True):
        assert (r["group"], r["transferred"]) == (second["group"], second["first"])
        assert r["positions"] == second["ignore_n"]
        scores = second["ignore"] + second["applicable"]
        targets = [second["ignore_n"]] * 2 + [second["applicable_n"]] * 2
        assert all(v is not None for v in scores) and len(scores) == len(targets)
        assert all(v == n for v, n in zip(scores, targets)) == (second["second"] == "pass")
        repeat_keep[key(r)] = second["second"]
    assert all(verdict(r["EMPTY"], r["n"]) == "fail" for r in rows("GAIN_REPEAT_RESULTS.json")["rows"])
    assert controls.keys() == draws.keys()
    wins = [k for k, outcome in draws.items() if outcome == ("pass", "fail")]
    status = Counter()
    reproduced_without_control = set()
    for k in wins:
        other = [controls[k][arm] for arm in ("FIGURE17_EMPTY", "CLOSED_E")]
        alternative = "pass" if "pass" in other else "unknown" if "unknown" in other else "fail"
        if alternative == "fail" and repeat_keep.get(k) == "pass":
            reproduced_without_control.add(controls[k]["group"])
        status[(repeat_keep.get(k, "unmeasured"), alternative)] += 1
    return dict(first_draw_pairs=len(wins), source_groups=len({controls[k]["group"] for k in wins}),
                applicable_assignments=len({(task, applicable) for task, _, applicable in wins}),
                ignore_assignments=len({(task, ignore) for task, ignore, _ in wins}),
                repeated_groups_without_observed_query_only_pass=len(reproduced_without_control),
                repeat_same_writer_and_alternative_query_only={
                    f"{again}/{other}": count for (again, other), count in sorted(status.items())})


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
