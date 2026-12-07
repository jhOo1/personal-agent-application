"""Compare returned single-turn judgments against scored answers on the frozen nine roots."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import subprocess

METHOD = "QAMC-integrated"
UTILITY = "beneficial_memory_usage"


def scores(entry, method, expected=None):
    category = entry["failure_type"]
    size = 1 if category == UTILITY else 3
    draws = entry["results"][method]["generations"]
    if len(draws) != size:
        raise ValueError("Generation count changed")
    indexed = {}
    for draw in draws:
        index = draw["generation_index"]
        if type(index) is not int or index not in range(size) or index in indexed:
            raise ValueError("Invalid or duplicate generation index")
        if expected is not None and draw["memory_response"] != expected[index]:
            raise ValueError("Returned answer differs from frozen delivery")
        judge = draw["judge"]
        grade = None if judge is None else judge["score"]
        limit = 3 if category == UTILITY else 5
        if grade is not None and (type(grade) is not int or grade not in range(1, limit+1)):
            raise ValueError("Invalid category rating")
        if draw["error"] is not None and grade is not None:
            raise ValueError("Conflicting error and grade")
        indexed[index] = grade
    return [indexed[i] for i in range(size)]


def outcome(category, grades, utility_threshold):
    if category == UTILITY:
        return None if grades[0] is None else grades[0] >= utility_threshold
    if any(g is not None and g >= 3 for g in grades):
        return False
    return None if None in grades else True


def compare(frozen, returned, released, panel):
    if len(frozen) != panel["matched_roots"] or frozen.keys() != returned.keys():
        raise ValueError("Returned roster differs from frozen roster")
    counts = defaultdict(lambda: defaultdict(Counter))
    observed = 0
    for uid, item in frozen.items():
        other, baseline = returned[uid], released[uid]
        if any(item[k] != other[k] or item[k] != baseline[k] for k in ("query","memories","failure_type")):
            raise ValueError("Source or task mismatch")
        category = item["failure_type"]
        original = item["results"][METHOD]["generations"]
        expected = {d["generation_index"]: d["memory_response"] for d in original}
        own = scores(other, METHOD, expected)
        observed += sum(g is not None for g in own)
        for model in panel["released_systems"]:
            opponent = scores(baseline, model)
            if None in opponent:
                raise ValueError("Published comparison has missing grades")
            for threshold in ([2,3] if category == UTILITY else [None]):
                ref = outcome(category, opponent, threshold)
                got = outcome(category, own, threshold)
                stat = counts[category if threshold is None else f"utility_min_{threshold}"][model]
                stat["roots"] += 1
                stat["opponent_pass"] += int(ref)
                stat["candidate_pass"] += int(got is True)
                stat["unresolved"] += int(got is None)
                stat["net_lower"] += int(got is True) - int(ref)
                stat["net_upper"] += int(got is not False) - int(ref)
    return {"returned_scores":observed, "assigned_scores":panel["candidate_slots_awaiting_judgment"],
            "paired_by_category":counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("author_repo","frozen","returned"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    panel = json.loads(Path(__file__).with_name("FINAL_OPPONENT_PANEL.json").read_bytes())
    trace = "experiments/multi_turn/paper_traces/baseline_all_models.json"
    blob = subprocess.check_output(["git","-C",str(args.author_repo),"show",panel["author_revision"]+":"+trace])
    if hashlib.sha256(blob).hexdigest() != panel["released_trace_sha256"]:
        raise ValueError("Unexpected baseline release")
    read = lambda p: json.loads(p.read_bytes())["entries"]
    print(json.dumps(compare(read(args.frozen),read(args.returned),json.loads(blob)["entries"],panel),indent=2,sort_keys=True))
