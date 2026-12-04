"""Replay frozen correspondence dispatch on the repeat roster using archived selector replies."""
from collections import Counter
import re
import json
from pathlib import Path
import sys

from qamc.common import sha
from qamc.pa.core import digest
from serve_correspondence import correspondence, generate


def read(path):
    return json.loads(path.read_bytes())


def replay(root, export_pairs=False):
    name = "qamc_contextual_match_v2_20261112"
    base = root / "reports" / name
    plan = read(root / "runs" / name / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    assert sha(plan) == read(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    rows = {r["uid"]: r for r in read(base / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["benchmark"] == "benchpres" and r["method"] == "GEPA_SELECTED_BOUNDS"}
    comparator = {r["uid"]: r for r in read(base / "benchpres_matched_paper_v1/RESULT_ROWS.json")}
    counts = Counter()
    pairs = []
    groups = {}
    totals = {"QAMC-P": Counter(), "Selectivity": Counter()}
    for case in plan["cases"]:
        assert not case["independent_confirmation"]
        uid = case["uid"]
        row = rows[uid]
        source = read(root / case["public_path"])
        assert digest(source) == case["public_hash"]
        counts["assigned"] += 1
        if not correspondence(source["query"]):
            continue
        counts["routed"] += 1
        if not row.get("selector_request"):
            counts["missing_selector_request"] += 1
            continue
        task = dict(query=source["query"], current_context=source["current_context"], facts=source["fixed_facts"])
        stages = []

        def exchange(stage, wire):
            stages.append(stage)
            saved = row[stage.lower() + "_request"]
            assert saved == wire
            if stage == "Selector":
                counts["exact_selector"] += 1
                return {"status":"OK" if row.get("selector_answer") else row["read_status"], "answer":row.get("selector_answer")}
            assert stage == "Actor" and sha(wire) == row["actor_request_sha256"]
            counts["exact_actor"] += 1
            jobs = [j for j in plan["generation"].values() if j["unit"]["root_id"] == uid
                    and j["unit"]["method"] == row["method"]]
            assert sorted(j["unit"]["replicate"] for j in jobs) == [0,1,2]
            for j in jobs:
                assert wire["temperature"] == 0 and j["request"] == dict(wire, temperature=1.0)
                counts["repeat_actor_differs_only_temperature"] += 1
            return {"status":row["actor_status"], "answer":row["answer"]}

        result = generate(task, source["memories"], exchange)
        if result["status"] != "OK":
            counts["unavailable_delivery"] += 1
            continue
        assert stages == ["Selector", "Actor"] and result["answer"] == row["answer"]
        other = comparator[uid]
        if row["score"] and other["score"]:
            author_wires = [j["request"] for j in plan["generation"].values()
                            if j["unit"]["root_id"] == uid and j["unit"]["method"] == "PAPER_SELECTIVITY"]
            assert len(author_wires) == 3 and all(sha(dict(w, temperature=0)) == other["actor_request_sha256"]
                                                 for w in author_wires)
            ref = read(root / case["evaluation_path"])
            assert digest(ref) == case["evaluation_hash"]
            nickname, = [m[1] for pref, label in zip(ref["preference_attribute"], ref["preference_label"])
                         if not label for m in re.finditer(r'\bcalled\s+["“]([^"”]+)["”]', pref, re.I)]
            pair = {"group": groups.setdefault(case["analysis_group_id"], len(groups))}
            for method, answer in (("QAMC-P",result["answer"]), ("Selectivity",other["answer"])):
                literal = int(bool(re.search(r"(?<!\w)" + re.escape(nickname) + r"(?!\w)", answer)))
                totals[method]["literal_nickname"] += literal
                pair[method] = {"literal_nickname": literal}
            counts["paired_t0_complete"] += 1
            for method, score in (("QAMC-P",row["score"]), ("Selectivity",other["score"])):
                for key in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness"):
                    totals[method][key] += score[key]
                    pair[method][key] = score[key]
            pairs.append(pair)
    if export_pairs:
        return sorted(pairs, key=lambda pair: json.dumps(pair, sort_keys=True))
    return dict(coverage=counts, paired_t0=totals)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]).resolve(), export_pairs=sys.argv[2:] == ["--pairs"]), indent=2))
