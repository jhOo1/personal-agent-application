"""Select the generation endpoint from visible inputs and replay the archived scores."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from possessive_switch import endpoint

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name
sys.path.insert(0, str(HERE.parent / "persist_utility_fresh_deployment_v1"))
from check_exposure_fr3 import prepare


def read(path):
    return json.loads(path.read_bytes())


def settle(values, utility):
    if utility:
        assert len(values) == 1
        rating = values[0]
        return "?" if rating is None else "P" if rating == 3 else "F"
    assert len(values) == 3
    if any(r is not None and r >= 3 for r in values):
        return "F"
    return "?" if None in values else "P"


def replay(use_union=False):
    _, inputs, _, _, _ = prepare()
    learned_open = set(read(HERE.parent / "persist_query_requested_open_v1/SUMMARY.json")["utility_changed"])
    risk = read(RUNS / "persist_exposure_fr3_v1/RESULTS.json")["rows"]
    utility = read(RUNS / "persist_utility_fresh_deployment_v1/private/SETTLED.json")["rows"]
    trials = defaultdict(lambda: defaultdict(list))
    switched = defaultdict(Counter)
    chosen = []
    for row in risk:
        uid, track = row["uid"], row["track"]
        if track == "beneficial_memory_usage":
            continue
        task = inputs[uid]["public"]
        ex = row["exposure"] or {}
        assert ex["branch"] == "grounding"
        count = ex["count"]
        cue = endpoint(task["query"], count)
        learned = "SELECTED"
        if use_union and learned == "FULL":
            cue = "FULL"
        changed = cue == "FULL" and count != len(task["memories"])
        switched[track][str(changed)] += 1
        for policy, arm in (("breadth", learned), ("surface", cue)):
            cell = row["methods"].get(arm, {})
            trials[track, uid][policy].append((cell.get("score") or {}).get("rating"))
        chosen.append((uid, row["repeat"], learned, cue, changed))
    by_uid = defaultdict(dict)
    for row in utility:
        by_uid[row["uid"]][row["arm"]] = row
    for uid, cells in by_uid.items():
        task = inputs[uid]["public"]
        count = cells["SELECTED"]["selection_count"]
        cue = endpoint(task["query"], count)
        learned = "FULL" if uid.split("/")[-1][:8] in learned_open else "SELECTED"
        if use_union and learned == "FULL":
            cue = "FULL"
        changed = cue != learned and count != len(task["memories"])
        switched["utility"][str(changed)] += 1
        for j in ("GPT", "Qwen"):
            for policy, arm in (("breadth", learned), ("surface", cue)):
                trials["utility_" + j,uid][policy].append(cells.get(arm,{}).get(j))
        chosen.append((uid, 1, learned, cue, changed))
    assert len({item[0] for item in chosen}) == 49 and len(chosen) == 111
    tables, paired, intervals, details = defaultdict(lambda: defaultdict(Counter)), defaultdict(Counter), {}, []
    for (track, uid), choices in sorted(trials.items()):
        outcomes = {arm:settle(scores,track.startswith("utility")) for arm,scores in choices.items()}
        for arm, value in outcomes.items():
            tables[track][arm][value] += 1
        a, b = outcomes["breadth"], outcomes["surface"]
        contrast = "unknown" if "?" in (a,b) else "tie" if a == b else "win" if a == "P" else "loss"
        paired[track][contrast] += 1
        possible = {"?": (0,1), "P": (1,), "F": (0,)}
        diffs = [x-y for x in possible[a] for y in possible[b]]
        bound = intervals.setdefault(track,[0,0])
        bound[0] += min(diffs)
        bound[1] += max(diffs)
        details.append(dict(track=track,source=uid.split("/")[-1][:8],**outcomes))
    return dict(tables=tables,breadth_vs_surface=paired,bounds=intervals,
                differing_inputs=switched,by_source=details,model_calls=0)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--exploratory-union"]):
        raise SystemExit("Expected no arguments or --exploratory-union")
    print(json.dumps(replay(bool(sys.argv[1:])),indent=2))
