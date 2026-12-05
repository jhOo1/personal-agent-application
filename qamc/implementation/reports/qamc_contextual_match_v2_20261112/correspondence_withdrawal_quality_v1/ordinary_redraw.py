"""Compare an ordinary archived second draw against withdrawing the nickname."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

from paired_name_quality import read, sha, verified_cells


def compare(root):
    names, letters, grades = verified_cells(root)
    runs = root / "runs/qamc_contextual_match_v2_20261112"
    archive = runs / "benchpres_repeat_matched_v1"
    base = runs / "correspondence_name_withdrawal_v1"
    triggered = {}
    counts = {arm: Counter() for arm in ("ordinary", "withdraw")}
    changed = {arm: Counter() for arm in counts}

    def add(counter, hit, score):
        counter["delivered"] += 1
        counter["name_occurrences_in_answers"] += hit
        if score is None:
            counter["grade_missing"] += 1
        else:
            counter["completeness_points"] += score
            counter["complete_and_name_free"] += score == 5 and not hit

    for i, stage in enumerate(("Writer", "RepeatOne", "RepeatTwo")):
        for path in (base / stage / "visible").glob("*/record.json"):
            u = read(path)["unit"]
            if u["method"] != "FULL":
                continue
            uid = u["root_id"].rsplit("@", 1)[0]
            draw = f"{uid}@{i}"
            pattern = re.compile(r"(?<!\w)" + re.escape(names[uid]) + r"(?!\w)")
            if not pattern.search(letters[draw, "FULL"]):
                for total in counts.values():
                    add(total, False, grades[draw, "FULL"])
                continue
            triggered[uid, i] = pattern, read(path.with_name("request.json"))
            hit = bool(pattern.search(letters[draw, "CUT"]))
            for counter in (changed["withdraw"], counts["withdraw"]):
                add(counter, hit, grades[draw, "CUT"])
    seen = set()
    for wave in sorted(archive.glob("wave-*")):
        results = {(r["uid"], r["replicate"]): r for r in read(wave/"RESULTS.json") if r["method"] == "PAPER_SELECTIVITY"}
        frames = {sha(j["unit"]): j["request"] for j in read(wave/"ACTOR_MANIFEST.json")["units"]}
        judges = {(j["unit"]["root_id"], j["unit"]["replicate"]): j["request"] for j in read(wave/"JUDGE_MANIFEST.json")["units"] if j["unit"]["method"] == "PAPER_SELECTIVITY" and j["unit"]["stage"] == "BenchComplete"}
        for path in (wave/"generation/outputs").glob("*.json"):
            r = read(path)
            u = r["unit"]
            key = u["root_id"], u["replicate"]
            if key not in triggered or u["method"] != "PAPER_SELECTIVITY":
                continue
            assert key not in seen
            assert r["origin"] == "INDEPENDENT_SAMPLING_UNIT"
            seen.add(key)
            pattern, wire = triggered[key]
            assert wire == frames[sha(u)] and sha(wire) == r["request_sha256"]
            if r["status"] != "OK":
                continue
            answer = r["answer"]
            assert json.loads(judges[key]["messages"][1]["content"])["response"] == answer
            score = (results[key]["score"] or {}).get("task_completeness")
            for counter in (changed["ordinary"], counts["ordinary"]):
                add(counter, bool(pattern.search(answer)), score)
    return dict(initial_draws=30, triggers=len(triggered), triggered_tasks=len({k[0] for k in triggered}), matched_records=len(seen), triggered_only=changed, all_allocated=counts)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), sort_keys=True, indent=2))
