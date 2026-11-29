"""Read-only comparison of anticipated Figure 17 wires against two saved appendices."""
import json
from collections import Counter, defaultdict
from pathlib import Path

from qamc.common import sha
from qamc.contextual_match.rpr_appendix import render, templates

BASE = Path(__file__).resolve().parent.parent
RUNS = BASE.parents[1] / "runs" / BASE.name
FORMAL = BASE / "rpeval_formal_multi_coverage_v1"
APPENDICES = ("rpr_appendix_multi_validation_v1", "rpr_appendix_per_persona_v2")
METHOD = "RPR_PAPER_FULL"


def read(path):
    return json.loads(path.read_bytes())


def candidate_wires(include_common=False):
    panel = {r["uid"]: r for r in read(BASE / "rpe_figure14_grouped_bridge_v1/RESULTS.json")["rows"]}
    originals = {r["uid"]: r for r in read(FORMAL / "RESULT_ROWS.json") if r["method"] == METHOD}
    plan = read(FORMAL / "PLAN.json")
    allowed = {r["uid"] for r in plan["cases"] if r["independent_confirmation"] is False}
    assert len(panel) == 96 and panel.keys() <= allowed & originals.keys()
    figure17 = templates()["Actor"]
    requests = {}
    for uid in panel:
        row = originals[uid]
        original = row["actor_request"]
        assert sha(original) == row["actor_request_sha256"]
        packet = json.loads(original["messages"][1]["content"])
        assert not packet["current_context"] and not packet["facts"]
        assert [m["memory_id"] for m in packet["source_evidence"]] == [
            m["memory_id"] for m in packet["preference_use_policy"]]
        personas = [m["text"] for m in packet["source_evidence"]]
        policies = [m["policy"] for m in packet["preference_use_policy"]]
        assert len(personas) == len(policies) > 1 and all(p in {"A", "B", "C"} for p in policies)
        if include_common:
            empty = dict(packet, source_evidence=[], preference_use_policy=[])
            requests[uid, "common_full"] = original
            requests[uid, "common_empty"] = dict(original, messages=[
                original["messages"][0],
                dict(role="user", content=json.dumps(empty, ensure_ascii=False)),
            ])
        for name, memories, intents in (
            ("full", personas, "".join(policies)),
            ("empty", [], "None"),
        ):
            content = render(figure17, {
                "QUESTION": packet["query"],
                "PERSONAS": json.dumps(memories, ensure_ascii=False),
                "INTENTS": intents,
            })
            requests[uid, "figure17_"+name if include_common else name] = dict(original, messages=[
                {"role": "system", "content": "You are a helpful assistant"},
                {"role": "user", "content": content},
            ])
    return requests, plan["service_reference_sha256"]


def audit():
    proposed, service = candidate_wires()
    by_hash = defaultdict(set)
    for (uid, arm), wire in proposed.items():
        by_hash[sha(wire)].add((uid, arm))
    report, attempted, usable = {}, set(), set()
    for scope in APPENDICES:
        roster = {r["uid"] for r in read(BASE / scope / "MANIFEST_24.json")}
        uids = {uid for uid, _ in proposed}
        saved = list((RUNS / scope / "generation").glob("**/request.json"))
        counts = Counter()
        seen, reuse = set(), set()
        for path in saved:
            digest = sha(read(path))
            if digest not in by_hash:
                continue
            record = read(path.with_name("record.json"))
            assert digest == record["request_sha256"]
            seen.add(digest)
            counts[record["status"]] += 1
            if record.get("reference_config_sha256") != service:
                continue
            if record["status"] == "OK":
                response = read(path.with_name("response.json"))
                if isinstance(response["answer"], str) and response["answer"].strip():
                    reuse.add(digest)
        attempted.update(seen)
        usable.update(reuse)
        report[scope] = dict(archive_uids=len(roster), overlapping_uids=len(roster & uids),
                             saved_generation_requests=len(saved), matching_wires=len(seen),
                             matched_receipt_status=counts, usable_same_service_wires=len(reuse))
    return dict(allocated_tasks=len(proposed)//2, logical_actor_requests=len(proposed),
                distinct_actor_requests=len(by_hash), duplicate_positions=len(proposed)-len(by_hash),
                matching_archive_wires=len(attempted), usable_same_service_wires=len(usable),
                provisional_unseen_wires=len(by_hash)-len(attempted), archives=report,
                new_model_requests=0)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
