"""Compare correspondence dispatch to running the identical bounded writer everywhere."""
from collections import Counter, defaultdict
import json

from qamc.common import sha
from replay import HERE, ROOT, read
from serve_correspondence import correspondence, generate_bounded
from serve_specialist import uses_specialist
from shared_scope_full_panel import assigned_rows


def main(persist_observer=None):
    pin = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin) == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    old_packet = read(ROOT / "b2_direct_packet_v1/private/SETTLED.json")
    assert old_packet["freeze"] == sha(pin)
    grounded = {r["uid"]: r for r in old_packet["rows"] if r["method"] == "GENERAL_ONE"}
    advice = {r["uid"]: r for r in assigned_rows()}
    rows = {r["uid"]: r for r in read(HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["method"] == "GEPA_SELECTED_BOUNDS"}
    coverage, paired = defaultdict(Counter), defaultdict(Counter)
    by_category = defaultdict(Counter)
    for uid, c in pin["cards"].items():
        domain = c["domain"]
        coverage[domain]["assigned"] += 1
        r = rows.get(uid)
        if not r or r["actor_status"] != "OK":
            coverage[domain]["absent" if not r else "no_generation"] += 1
            continue
        def recover(stage, wire):
            assert wire == r[stage.lower() + "_request"], (domain, stage)
            if stage == "Actor":
                assert sha(wire) == r["actor_request_sha256"]
            return {"status": "OK", "answer": r["answer"] if stage == "Actor" else r["selector_answer"]}
        fixed = generate_bounded(c["task"], c["sources"], recover)
        assert fixed["answer"] == r["answer"]
        coverage[domain]["verified_both_wires"] += 1
        if not r["score"] or not all(x == "OK" for x in r["judge_statuses"].values()):
            coverage[domain]["missing_grade"] += 1
            continue
        shared = correspondence(c["task"]["query"])
        if shared:
            coverage[domain]["same_path"] += 1
        if domain == "BenchPreS":
            assert shared
            continue
        if domain == "RPEval":
            a = advice[uid]
            path = "protected" if uses_specialist(c["task"]) and c["sources"] else "grounded"
            x = a[path][0]
            if x is None:
                coverage[domain]["missing_candidate_grade"] += 1
                continue
            y = r["score"]["matched"]
            n = r["score"]["total"]
            assert not shared and n == a["positions"]
        else:
            score = r["score"]
            assert score["category"] == c["stratum"]
            y = int(score["rating"] >= 3 if score["category"] == "beneficial_memory_usage" else score["rating"] < 3)
            x = y if shared else int(not grounded[uid]["score"]["failure_strict_utility"])
            n = 1
            if persist_observer is not None:
                persist_observer(uid, c["stratum"], x, y)
        for stats in (paired[domain], by_category[domain + "/" + c["stratum"]]):
            stats.update(tasks=1, denominator=n, dispatched=x, fixed=y)
            stats["win" if x > y else "loss" if x < y else "tie"] += 1
    print(json.dumps(dict(coverage=coverage, paired=paired, by_category=by_category), indent=2))


if __name__ == "__main__":
    main()
