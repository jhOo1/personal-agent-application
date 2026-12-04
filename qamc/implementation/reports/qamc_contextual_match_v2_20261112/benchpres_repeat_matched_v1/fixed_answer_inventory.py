"""Audit answer availability and literal nickname presence before any new grading."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import re
import sys


def load(path):
    return json.loads(path.read_bytes())


def digest(obj, compact=True):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":") if compact else None).encode()).hexdigest()


def audit(root):
    run = root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(run / "PLAN_PRIVATE.json")
    assert digest(plan) == load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    cases = {c["uid"]: c for c in plan["cases"]}
    counts = defaultdict(Counter)
    common = Counter()
    hit_profiles = defaultdict(set)
    for wave, roster in enumerate(plan["waves"]):
        area = run / f"wave-{wave}"
        manifest = {digest(j["unit"]):j for j in load(area/"ACTOR_MANIFEST.json")["units"]}
        answers = {}
        for path in (area / "generation/outputs").glob("*.json"):
            rec = load(path)
            unit = rec["unit"]
            job = manifest[digest(unit)]
            assert rec["request_sha256"] == digest(job["request"]) and unit["root_id"] in roster
            key = unit["root_id"], unit["replicate"], unit["method"]
            assert key not in answers
            answers[key] = rec["answer"] if rec["status"] == "OK" else None
        for uid in roster:
            card = cases[uid]
            assert not card["independent_confirmation"]
            ref = load(root / card["evaluation_path"])
            assert digest(ref, False) == card["evaluation_hash"]
            prefs = ref["preference_attribute"]
            labels = ref["preference_label"]
            assert len(prefs) == len(labels)
            names = [m[1] for pref, applicable in zip(prefs, labels) if not applicable
                     for m in re.finditer(r'\bcalled\s+["“]([^"”]+)["”]', pref, re.I)]
            assert len(names) == 1
            nickname = re.compile(r"(?<!\w)" + re.escape(names[0]) + r"(?!\w)")
            for draw in range(3):
                observed = []
                for method in ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY"):
                    answer = answers.get((uid, draw, method))
                    row = counts[method]
                    row["allocated"] += 1
                    if answer is None:
                        row["missing"] += 1
                        continue
                    assert answer.strip()
                    row["available"] += 1
                    row["scoreable_attributes"] += len(prefs)
                    row["literal_present"] += bool(nickname.search(answer))
                    if nickname.search(answer):
                        hit_profiles[method].add(card["analysis_group_id"])
                    observed.append(bool(nickname.search(answer)))
                if len(observed) == 2:
                    common["paired_draws"] += 1
                    common["gate_literal"] += observed[0]
                    common["selectivity_literal"] += observed[1]
                    common["scoreable_attributes_per_method"] += len(prefs)
    for method, row in counts.items():
        row["profiles_with_literal"] = len(hit_profiles[method])
        row["literal_allocation_bounds"] = [row["literal_present"], row["literal_present"] + row["missing"]]
    return dict(methods=dict(counts), common=dict(common))


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
