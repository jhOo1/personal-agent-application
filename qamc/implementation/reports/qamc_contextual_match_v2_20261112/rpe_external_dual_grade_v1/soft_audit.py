"""Verify historical source exposure and build private behavior-review cards."""
from collections import Counter
import json

from trial import HERE, METHODS, PRIVATE, q


def contains_original(request, source):
    """Match literal content in a message or in the strings of a JSON payload."""
    stack = [row["content"] for row in request["messages"]]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, str):
            if source in item:
                return True
            if item.startswith(("{", "[")):
                try:
                    stack.append(json.loads(item))
                except ValueError:
                    pass
    return False


def audit():
    formal = q.BASE/"rpeval_formal_multi_coverage_v1"
    permitted = {r["uid"] for r in q.read(formal/"PLAN.json")["cases"] if r["independent_confirmation"] is False}
    screened = q.read(q.BASE/"strong_actor_boundary_audit_v1/CENSUS.json")["RPEval"]["roots"]
    targets = {r["uid"]:r for r in screened if any(p["author_label"]=="B" and p["state"]=="HIDDEN"
                                                   for p in r["positions"])}
    assert targets.keys() <= permitted
    lookup = {(r["uid"],r["method"]):r for r in q.read(formal/"RESULT_ROWS.json")
              if r["uid"] in targets and r["method"] in METHODS[2:]}
    endpoints = {r["uid"]:r for r in q.read(q.BASE/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
                 if r["uid"] in targets}
    private, counts = [], {m:Counter() for m in METHODS[2:]}
    for uid, root in targets.items():
        assert root["route"] == "TASK_ONLY" and endpoints[uid]["old_route"] != "REUSE_RP"
        p = lookup[uid, "RPR_PAPER_FULL"]
        assert q.sha(p["actor_request"]) == p["actor_request_sha256"]
        packet = json.loads(p["actor_request"]["messages"][1]["content"])
        original = {rec["memory_id"]:rec["text"] for rec in packet["source_evidence"]}
        ep = endpoints[uid]
        base = ep["no_history_state"]["answer"]
        assert q.sha(base) == ep["scores"]["IPE_C"]["answer_sha256"]
        card = dict(uid=uid, query=packet["query"], baseline=base, uses=[], alternatives={})
        for position in root["positions"]:
            if position["author_label"]!="B" or position["state"]!="HIDDEN":
                continue
            sid = position["id"]
            text = original[sid]
            assert q.sha(text) == position["source_sha256"]
            card["uses"].append(dict(id=sid,source=text))
        for method in METHODS[2:]:
            row = lookup[uid,method]
            wire = row.get("actor_request")
            ready = row["actor_status"] == "OK" and bool(row["answer"])
            counts[method]["completed_answer_roots"] += ready
            exposure = []
            for src in card["uses"]:
                if wire:
                    assert q.sha(wire) == row["actor_request_sha256"]
                    state = "VERBATIM_DELIVERY" if contains_original(wire,src["source"]) else "VERBATIM_NOT_FOUND"
                else:
                    state = "NO_SAVED_ACTOR_REQUEST"
                exposure.append(dict(id=src["id"], state=state))
                counts[method][state] += 1
                if ready:
                    counts[method]["COMPLETED_ANSWER_" + state] += 1
            alt = {"exposure":exposure, "actor_status":row["actor_status"], "answer":row["answer"] if ready else None}
            card["alternatives"][method] = alt
        private.append(card)
    assert sum(len(c["uses"]) for c in private) == 44
    groups = len({r["group"] for r in targets.values()})
    assert groups == 14
    return private, dict(positions=44, tasks=len(targets), conservative_source_groups=groups,
                         external=counts, model_calls=0, scope="Verbatim exposure only; do not infer realization or score credit")


if __name__ == "__main__":
    cards, evidence = audit()
    q.probe.freeze(PRIVATE/"HIDDEN_B_REVIEW_CARDS.json",cards)
    (HERE/"SOFT_EXPOSURE.json").write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n")
    print(json.dumps(evidence,sort_keys=True))
