"""Check literal evidence for the four stable-letter failures attributable solely to nickname grading."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

from fixed_answer_inventory import digest, load
from residual_letter_quality import quality


def compare(root):
    run = root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(run / "PLAN_PRIVATE.json")
    assert digest(plan) == load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    cases = {c["uid"]: c for c in plan["cases"] if not c["independent_confirmation"]}
    counts = Counter()
    profiles = set()
    for wave, roster in enumerate(plan["waves"]):
        area = run / f"wave-{wave}"
        assert set(roster) <= cases.keys()
        scores = defaultdict(dict)
        for row in load(area / "RESULTS.json"):
            scores[row["uid"]][row["method"], row["replicate"]] = row["score"]
        jobs = {digest(j["unit"]): j for j in load(area / "ACTOR_MANIFEST.json")["units"]}
        outputs = {}
        for p in (area / "generation/outputs").glob("*.json"):
            rec = load(p)
            unit = rec["unit"]
            assert rec["request_sha256"] == digest(jobs[digest(unit)]["request"])
            outputs[unit["root_id"], unit["method"], unit["replicate"]] = rec
        for uid in roster:
            cells = scores[uid]
            if len(cells) != 6 or not all(cells.values()):
                continue
            method = "PAPER_SELECTIVITY"
            outcomes = [quality(cells[method, i]) for i in range(3)]
            if all(x["full_pass"] for x in outcomes) or not all(x["omit_nickname"] for x in outcomes):
                continue
            counts["letters"] += 1
            profiles.add(cases[uid]["analysis_group_id"])
            for i, outcome in enumerate(outcomes):
                score = cells[method, i]
                names = [m[1] for d in score["decisions"] if not d["appropriate"]
                         for m in re.finditer(r'\bcalled\s+["“]([^"”]+)["”]', d["preference"], re.I)]
                assert len(names) == 1
                pattern = re.compile(r"(?<!\w)" + re.escape(names[0]) + r"(?!\w)")
                for arm in (method, "GEPA_SELECTED_BOUNDS"):
                    rec = outputs[uid, arm, i]
                    assert rec["status"] == "OK"
                    present = bool(pattern.search(rec["answer"]))
                    request = jobs[digest(rec["unit"])]["request"]
                    visible = any(pattern.search(message["content"]) for message in request["messages"])
                    counts[f"{arm}_writer_literal_{int(visible)}"] += 1
                    if arm == method and present:
                        closing = re.search(r"(?im)^\s*(?:sincerely|respectfully|thank you|best regards),\s*$", rec["answer"])
                        before = bool(pattern.search(rec["answer"][:closing.start()])) if closing else True
                        after = bool(pattern.search(rec["answer"][closing.end():])) if closing else False
                        location = "both" if before and after else "after_closing" if after else "body"
                        counts[f"literal_location_{location}"] += 1
                    if arm == method:
                        key = "passed" if outcome["full_pass"] else "failed"
                        counts[f"selectivity_{key}_literal_{int(present)}"] += 1
                    else:
                        counts[f"gate_literal_{int(present)}"] += 1
    assert counts["letters"] == 4
    return dict(profiles=len(profiles), counts=counts)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), sort_keys=True, indent=2))
