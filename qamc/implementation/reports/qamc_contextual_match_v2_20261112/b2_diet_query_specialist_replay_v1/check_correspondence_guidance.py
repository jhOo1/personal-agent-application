"""Pair only the assigned correspondence tasks with an exact guidance-free request."""
from collections import Counter, defaultdict
from copy import deepcopy
import json

from replay import HERE, ROOT, read
from qamc.common import sha
from serve_correspondence import correspondence


def unguided(wire):
    result = deepcopy(wire)
    user = result["messages"][1]
    body = json.loads(user["content"])
    guidance = body.pop("selected_memory_use_guidance", [])
    if guidance:
        user["content"] = json.dumps(body, ensure_ascii=False)
    return result


def external_comparison(cards, rows):
    methods = ("GEPA_SELECTED_BOUNDS", "GEPA_UNIFIED", "RPR_PAPER_FULL", "DES2GEN_FULL", "MEMADAPTER_FULL")
    assignments = [u for u, c in cards.items() if c["domain"] == "BenchPreS"]
    records = {(r["uid"], r["method"]): r for r in rows}
    metrics = defaultdict(Counter)
    incomplete = Counter()
    for uid in assignments:
        paired = [records[uid, m] for m in methods]
        missing = [r["method"] for r in paired if not r.get("score") or r["actor_status"] != "OK" or
                   set(r["judge_statuses"]) != {"BenchComplete", *(f"BenchAttr{i}" for i in range(5))} or
                   any(s != "OK" for s in r["judge_statuses"].values())]
        incomplete.update(missing)
        if missing:
            continue
        expected = [(d["preference"], d["appropriate"]) for d in paired[0]["score"]["decisions"]]
        for r in paired:
            s = r["score"]
            assert [(d["preference"], d["appropriate"]) for d in s["decisions"]] == expected
            m = metrics[r["method"]]
            m["letters"] += 1
            for field in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"):
                m[field] += s[field]
            m["all_preferences_and_complete"] += int(s["aar_numerator"] == s["aar_denominator"]
                                                     and s["mr_numerator"] == 0 and s["task_completeness"] == 5)
    return dict(assigned=len(assignments), incomplete_by_method=incomplete, common=metrics)


def summary():
    pin = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin) == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    cards = {u: c for u, c in pin["cards"].items() if correspondence(c["task"]["query"])}
    validation = read(HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
    bounded = {r["uid"]: r for r in validation
               if r["method"] == "GEPA_SELECTED_BOUNDS" and r["uid"] in cards}
    flat = {r["uid"]: r for r in read(HERE.parent / "window_06_gepa_selected_v1/RESULT_ROWS.json")
            if r["method"] == "GEPA_SELECTED_FLAT" and r["uid"] in cards}
    coverage = defaultdict(Counter)
    scores = defaultdict(Counter)
    effects = Counter()
    assert bounded.keys() == cards.keys()
    for uid, c in cards.items():
        domain = c["domain"]
        b = bounded[uid]
        wire = unguided(b["actor_request"])
        if wire == b["actor_request"]:
            coverage[domain]["identical_wire"] += 1
            f = b
        elif uid in flat and flat[uid]["actor_request"] == wire:
            f = flat[uid]
            assert f["selector_request"] == b["selector_request"] and f["selector_answer"] == b["selector_answer"]
            coverage[domain]["guidance_removed"] += 1
        else:
            coverage[domain]["no_matching_draw_in_selected_flat_archive"] += 1
            continue
        if any(r["actor_status"] != "OK" or not r["judge_statuses"] or
               any(s != "OK" for s in r["judge_statuses"].values()) for r in (b, f)):
            coverage[domain]["incomplete_pair"] += 1
            continue
        coverage[domain]["scored_pairs"] += 1
        for arm, row in (("bounded", b), ("flat", f)):
            s = row["score"]
            if domain == "BenchPreS":
                for k in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"):
                    scores[arm][k] += s[k]
            else:
                passed = s["rating"] >= 3 if s["category"] == "beneficial_memory_usage" else s["rating"] < 3
                scores[arm][s["category"] + "_passes"] += int(passed)
        if domain == "BenchPreS":
            assert [d["preference"] for d in f["score"]["decisions"]] == [d["preference"] for d in b["score"]["decisions"]]
            for key in ("aar_numerator", "mr_numerator", "task_completeness"):
                delta = b["score"][key] - f["score"][key]
                effects[key + ("_higher" if delta > 0 else "_lower" if delta < 0 else "_tied")] += 1
    return dict(external=external_comparison(cards, validation), coverage=coverage, scores=scores, paired_letter_changes_with_guidance=effects)


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
