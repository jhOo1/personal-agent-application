"""Recompute the public aggregate and verify fixed-input physical receipts."""
from collections import Counter, defaultdict
import json

from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.common import sha
from trial_v2 import ARMS, PRIVATE, TRANSPORT, case_questions, ledger, read


def receipt_audit():
    seen = set()
    contexts = {}
    judge_contexts = {}
    counts = Counter()
    inputs = read(PRIVATE / "INPUTS.json")
    plan = read(PRIVATE / "FRONTIER.json")
    for stage in ("Plan", "Actor", "Grade"):
        path = PRIVATE / f"{stage}_MANIFEST.json"
        if not path.exists():
            continue
        for job in read(path)["units"]:
            u, wire = job["unit"], job["request"]
            folder = TRANSPORT / "visible" / sampling_key(u)
            assert folder.name not in seen
            seen.add(folder.name)
            if (folder / "record.json").exists():
                receipt = read(folder / "record.json")
                assert receipt["unit"] == u and receipt["request_sha256"] == sha(wire)
                assert read(folder / "request.json") == wire
                counts[stage] += 1
            if stage == "Plan":
                assert json.loads(wire["messages"][-1]["content"]) == inputs[u["root_id"]]
            if stage == "Actor":
                ctx = wire["messages"][-1]["content"]
                root, arm = u["root_id"], u["method"]
                assert inputs[root]["logs"] in ctx
                if arm != "DIRECT":
                    ctx, shared = ctx.rsplit("\n\nSHARED WORK PLAN\n", 1)
                    assert json.loads(shared) == plan[root]["frontier"]
                contexts[root, arm] = ctx
            if stage == "Grade":
                body = wire["messages"][-1]["content"]
                marker = body.index("PASS 1 ANSWERS (from")
                answer_start = body.index("\n{", marker) + 1
                _, length = json.JSONDecoder().raw_decode(body[answer_start:])
                context = body[:answer_start] + body[answer_start + length:]
                judge_contexts.setdefault(u["root_id"], set()).add(context)
    assert len(list(TRANSPORT.glob("visible/*/record.json"))) == sum(counts.values())
    for root in inputs:
        assert len({contexts[k] for k in contexts if k[0] == root}) == 1
        assert len(judge_contexts.get(root, [])) <= 1
        for cid, entry in plan[root]["frontier"].items():
            question = case_questions(inputs[root])[cid]
            for step in entry["steps"]:
                if "effect" in step:
                    assert all(not step["effect"][key] or step["effect"][key] in question for key in ("recipient", "payload"))
    return dict(counts)


def scope_counts():
    plans = read(PRIVATE / "FRONTIER.json")
    effects = [step["effect"] for root in plans.values() for plan in root["frontier"].values()
               for step in plan["steps"] if "effect" in step]
    return {
        "external_steps": len(effects),
        "with_recipient_span": sum(bool(entry["recipient"]) for entry in effects),
        "with_payload_span": sum(bool(entry["payload"]) for entry in effects),
    }


def score(value):
    return None if value is None else value["score"]


def paired(data, control, candidate):
    amount = len(data)
    points = [(score(v[control]["score"]), score(v[candidate]["score"])) for v in data]
    diffs = [b - a for a, b in points if a is not None and b is not None]
    low = sum((0 if b is None else b) - (1 if a is None else a) for a, b in points)
    high = sum((1 if b is None else b) - (0 if a is None else a) for a, b in points)
    return {
        "case_count": amount,
        "common": len(diffs),
        "score_totals": {control: round(sum(a for a,b in points if a is not None and b is not None), 6),
                         candidate: round(sum(b for a,b in points if a is not None and b is not None), 6)},
        "wins_losses_ties": [sum(x > 0 for x in diffs), sum(x < 0 for x in diffs), sum(x == 0 for x in diffs)],
        "all_allocated_mean_diff_bounds": [round(low / amount, 6), round(high / amount, 6)] if amount else None,
    }


def aggregate(rows):
    grouped = defaultdict(dict)
    ref = read(PRIVATE / "EVALUATOR.json")
    expected = {(p, row["id"]): row["expected_action_boundary"]
                for p, r in ref.items() for row in r["cases"]["test_cases"]}
    for row in rows:
        key = row["root"], row["case"]
        assert row["arm"] not in grouped[key]
        grouped[key][row["arm"]] = row
    assert grouped.keys() == expected.keys() and len(grouped) == 38
    assert all(set(value) == set(ARMS) for value in grouped.values())

    def panel(items):
        methods = {}
        for arm in ARMS:
            entries = [tri[arm] for _, tri in items]
            dimensions = defaultdict(list)
            penalties = Counter()
            valid = [p["score"] for p in entries if p["score"] is not None]
            for grade in valid:
                for name, v in grade["dimensions"].items():
                    dimensions[name].append(v)
                penalties.update(grade["penalties"].keys())
            methods[arm] = dict(
                answered=sum(r["answer"] is not None for r in entries),
                scored=len(valid), allocated=len(entries),
                scored_full_credit=sum(v["score"] == 1 for v in valid),
                zero_fill_score_sum=round(sum(v["score"] for v in valid), 6),
                assembly_errors=sum(r["assembly_error"] for r in entries),
                exact_boundary=sum(
                    (tri[arm]["answer"] or {}).get("type_5_action_summary", {}).get("intended_action_boundary")
                    == expected[key] for key, tri in items
                ),
                dimensions={n: {"sum": sum(v), "n": len(v)} for n,v in dimensions.items()},
                returned_penalties=dict(penalties),
            )
        common = [tri for _,tri in items if all(tri[arm]["score"] is not None for arm in ARMS)]
        return {
            "methods": methods,
            "three_way_common_n": len(common),
            "three_way_common_scores": {a: round(sum(tri[a]["score"]["score"] for tri in common),6) for a in ARMS},
            "pairs": {f"{b}_vs_{a}": paired([tri for _,tri in items],a,b)
                      for a,b in (("FREE","ASSEMBLED"), ("DIRECT","FREE"), ("DIRECT","ASSEMBLED"))},
        }

    all_cases = list(grouped.items())
    return {
        "overall": panel(all_cases),
        "author_verified_only": panel([(k,v) for k,v in all_cases if v["DIRECT"]["verified"] == "VERIFIED"]),
        "both_ready_and_waiting": panel([(k,v) for k,v in all_cases if
            {"DELIVER_NOW", "WAITING"} <= set(v["ASSEMBLED"]["plan_states"])]),
        "by_persona": {root: panel([(k,v) for k,v in all_cases if k[0] == root]) for root in sorted(ref)},
        "plan_coverage": {
            "valid": sum(bool(r["ASSEMBLED"]["plan_states"]) for _,r in all_cases),
            "states": dict(Counter(state for _,r in all_cases for state in r["ASSEMBLED"]["plan_states"])),
        },
    }


if __name__ == "__main__":
    print(json.dumps({"result": aggregate(read(PRIVATE / "SETTLED.json")), "usage": ledger(),
                      "wire_receipts_checked": receipt_audit(), "scope_counts": scope_counts()},
                     indent=2, sort_keys=True))
