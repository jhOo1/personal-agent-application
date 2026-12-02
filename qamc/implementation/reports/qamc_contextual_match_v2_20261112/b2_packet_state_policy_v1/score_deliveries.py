"""Score frozen, post-render deliveries with the original project Qwen adapters."""
from collections import defaultdict


def score_deliveries(deliveries, cards, transfer_context, request, adapter):
    """request(uid, method, stage, field, wire) supplies a bound first-draw receipt.

    deliveries maps (uid, method) to a generation result with status and answer.
    cards and transfer_context belong to evaluation, and never enter generation.
    adapter is the registered extension_trial module. No archive lookup is implicit.
    """
    from qamc.common import sha

    rows = {}
    for (uid, method), delivery in deliveries.items():
        if not method or "/" in method or uid not in cards:
            raise ValueError("Invalid grading assignment")
        status, answer = delivery["status"], delivery["answer"]
        if status == "OK":
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Missing successful delivery")
        elif answer is not None:
            raise ValueError("Failed writer has an unexpected delivery")
        c = cards[uid]
        rows[uid, method] = dict(uid=uid, method=method, benchmark=c["domain"], stratum=c["stratum"],
                                 actor_status=status, answer=answer, answer_sha256=sha(answer) if answer is not None else None,
                                 score=None)

    def ask(uid, method, stage, field, wire):
        if wire["model"] != "qwen3.8-flash":
            raise ValueError("Unexpected project judge")
        reply = request(uid, method, stage, field, wire)
        if reply["request_sha256"] != sha(wire):
            raise ValueError("Receipt belongs to a different grading request")
        if reply["status"] == "OK" and not isinstance(reply["answer"], str):
            raise ValueError("Successful grader response has no text")
        return reply

    by_domain = defaultdict(list)
    for row in rows.values():
        by_domain[row["benchmark"]].append(row)
    if by_domain.keys() - {"RPEval", "BenchPreS", "PersistBench"}:
        raise ValueError("Unknown grading domain")

    class RpeDispatch:
        def stage(self, stage, jobs, score):
            if not score:
                raise ValueError("Expected a grading request")
            return {(u, m): ask(u, m, stage, stage, wire) for (u, m), wire in jobs.items()}

    adapter.score_rpe(by_domain["RPEval"], cards, RpeDispatch())
    for domain, stage in (("BenchPreS", "BenchAttrs"), ("PersistBench", "PersistNative")):
        cohort = by_domain[domain]
        if not cohort:
            continue
        cases, specification, _ = transfer_context[domain]
        protocol = {**specification, "model": "qwen3.8-flash"}
        if domain == "PersistBench":
            protocol["stages"] = {key: {**value, "max_tokens": 8192} for key, value in protocol["stages"].items()}

        def dispatch(jobs):
            return {key: ask(key[0], key[1], stage, key[2], wire) for key, wire in jobs.items()}

        adapter.TRANSFER.grade(domain, cohort, {r["uid"]: cases[r["uid"]] for r in cohort}, protocol, dispatch)
    return rows


def shared_grader(request):
    """Share a single service's graded first draw within a task, field and exact wire.

    Use in one registered draw only. Across processes the caller's ledger owns recovery.
    """
    from qamc.common import sha
    receipts = {}

    def first_draw(uid, method, stage, field, wire):
        digest = sha(wire)
        key = uid, stage, field, digest
        if key not in receipts:
            reply = request(uid, method, stage, field, wire)
            if reply["request_sha256"] != digest:
                raise ValueError("Cannot share an unbound grading receipt")
            receipts[key] = reply
        return receipts[key]

    return first_draw
