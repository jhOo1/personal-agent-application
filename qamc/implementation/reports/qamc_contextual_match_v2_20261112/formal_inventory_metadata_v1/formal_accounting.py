"""Verify the closed independent run against actual receipts and replay each generation."""
import json
from collections import Counter, defaultdict
import sys

from formal_run import BASE, DEPLOY, PRIVATE, OUT, MODEL, public_cards, fresh_rp, sha


def read(path):
    return json.loads(path.read_bytes())


def report():
    sys.path.insert(0, str(DEPLOY))
    from serve_correspondence import generate
    results = read(PRIVATE / "ANSWERS.json")
    roster = read(PRIVATE / "ROSTER.json")
    grades = read(PRIVATE / "GRADES.json")["outcomes"]
    summary = read(PRIVATE / "SUMMARY.json")
    pin = read(PRIVATE / "PIN.json")
    methods = {"QAMC": generate, "RP": fresh_rp.generate}
    receipts = {}
    judge = {}
    calls, tokens, unknown, statuses = Counter(), Counter(), Counter(), Counter()
    for path in OUT.glob("*/visible/*/record.json"):
        meta = read(path)
        wire = read(path.with_name("request.json"))
        digest = sha(wire)
        assert meta["request_sha256"] == digest and meta["reference_config_sha256"] == pin["service"]
        assert meta["automatic_retries"] == 0 and wire["model"] == MODEL
        scoring = path.parents[2].name == "SingleJudge"
        arm = "grading" if scoring else meta["unit"]["method"]
        assert scoring or arm in methods
        store, key = (judge, digest) if scoring else (receipts, (arm, digest))
        assert key not in store
        status = meta["status"]
        answer = read(path.with_name("response.json"))["answer"] if status == "OK" else None
        store[key] = dict(status=status, answer=answer, request_sha256=digest)
        calls[arm] += 1
        statuses[status] += 1
        usage = meta.get("usage") or {}
        if type(usage.get("total_tokens")) is int:
            tokens[arm] += usage["total_tokens"]
        else:
            unknown[arm] += 1

    consumers = defaultdict(list)
    context_groups = defaultdict(set)
    for uid,(task,sources) in public_cards(roster).items():
        row = roster[uid]
        context_groups[row["query_sha256"], row["facts_sha256"]].add(task["current_context"])
        for arm, method in methods.items():
            def replay(role, wire):
                key = (arm, sha(wire))
                consumers[key].append(uid)
                return receipts[key]
            observed = method(task, sources, replay)
            expected = results[uid][arm]
            assert (observed["status"], observed["answer"]) == (expected["status"], expected["answer"])
    assert consumers.keys() == receipts.keys()
    used = {cell["judge_request_sha256"] for item in grades.values()
            for cell in item.values() if "judge_request_sha256" in cell}
    assert used == judge.keys() and len(judge) == summary["distinct_judge_requests"]
    missing_reasons = {arm:dict(Counter(item[arm]["missing_reason"] for item in grades.values()
                                        if item[arm]["missing_reason"])) for arm in methods}
    return dict(physical_requests=dict(calls), missing_score_reasons=missing_reasons, reported_tokens=dict(tokens),
                missing_usage={stage:unknown[stage] for stage in calls},
                receipt_status=dict(statuses), automatic_retries=0,
                logical_generation_calls={a:sum(len(v) for (m,_),v in consumers.items() if m==a)
                                          for a in methods},
                cross_task_shared_wires={a:sum(len(set(v))>1 for (m,_),v in consumers.items() if m==a)
                                         for a in methods},
                replayed_terminal_arms=sum(map(len,results.values())),
                current_context_mismatch_groups=sum(len(v)>1 for v in context_groups.values()))


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
