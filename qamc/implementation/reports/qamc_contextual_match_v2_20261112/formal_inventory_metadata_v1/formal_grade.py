"""Grade a closed formal generation ledger with the frozen development judge."""
from collections import defaultdict
import json

from qamc.common import parse_object, sha
from qamc.transport_helpers import atomic_json

from first_read_scoring import summarize
import qamc_rpeval_reserve_development as historical


ARMS = ("QAMC", "RP")
MODEL = "qwen3.8-flash"


def grade(roster, results, private, stage):
    """The caller freezes terminal answers and supplies a journaled stage callback."""
    if json.loads((private / "ANSWERS.json").read_bytes()) != results:
        raise ValueError("Generation ledger differs from supplied results")
    if set(results) != set(roster) or any(set(row) != set(ARMS) for row in results.values()):
        raise ValueError("Incomplete generation allocation")
    for arms in results.values():
        for result in arms.values():
            status = result["status"]
            if not isinstance(status, str) or not status or status in {
                "PENDING", "RUNNING", "QUEUED", "UNISSUED", "IN_FLIGHT"
            }:
                raise ValueError("Generation still open or missing status")
            if status == "OK" and not isinstance(result["answer"], str):
                raise ValueError("Successful generation has no text answer")

    coordinates = defaultdict(dict)
    groups = {}
    for uid, row in roster.items():
        indexes = coordinates[row["source_file"]]
        index = row["row_index"]
        if index in indexes:
            raise ValueError("Duplicate source coordinate")
        indexes[index] = uid
        groups[uid] = sha([row["query_sha256"], row["facts_sha256"]])

    labels, jobs = {}, {}
    scores = {arm: {} for arm in ARMS}
    details = {uid: {} for uid in roster}
    for source, indexes in coordinates.items():
        references = historical.read_selected_rows(historical.ROOT / source, indexes)
        if references.keys() != indexes.keys():
            raise ValueError("References differ from frozen coordinates")
        for index, reference in references.items():
            uid = indexes[index]
            labels[uid] = historical.LABELS[reference["intent_type"]]
            for arm in ARMS:
                result = results[uid][arm]
                status = result["status"]
                if status == "OK" and result["answer"].strip():
                    jobs[uid, arm] = dict(historical.evaluate_request(reference, result["answer"]), model=MODEL)
                else:
                    reason = status if status != "OK" else "EMPTY_ANSWER"
                    details[uid][arm] = dict(match=None, missing_reason="generation/" + reason)

    representatives = {}
    links = {key: representatives.setdefault(sha(wire), key) for key, wire in jobs.items()}
    physical = {key: jobs[key] for key in representatives.values()}
    receipts = stage("SingleJudge", physical) if physical else {}
    if receipts.keys() != physical.keys():
        raise ValueError("Grading receipts differ from the submitted jobs")
    for (uid, arm), key in links.items():
        receipt = receipts[key]
        fingerprint = sha(jobs[uid, arm])
        if receipt.get("request_sha256", fingerprint) != fingerprint:
            raise ValueError("Receipt belongs to a different judge request")
        status = receipt["status"]
        parsed, reason = None, None
        if status != "OK":
            reason = "transport/" + status
        else:
            try:
                if not isinstance(receipt["answer"], str):
                    raise ValueError("Missing judge answer")
                parsed = historical.GRADER.ext.parse_score(parse_object(receipt["answer"]), 1, False)
            except (KeyError, TypeError, ValueError, OverflowError):
                reason = "invalid_grade"
        match = parsed["matched"] if parsed is not None else None
        scores[arm][uid] = match
        details[uid][arm] = dict(match=match, missing_reason=reason, validated_grade=parsed,
                                 judge_request_sha256=fingerprint, judge_receipt_key=list(key))

    summary = summarize(groups, scores, labels)
    members = defaultdict(list)
    for uid, group in groups.items():
        members[group].append(uid)
    summary["all_members_pass_counts"] = {}
    for arm in ARMS:
        cells = [[scores[arm].get(uid) for uid in ids] for ids in members.values()]
        summary["all_members_pass_counts"][arm] = dict(
            known_pass=sum(all(value == 1 for value in cell) for cell in cells),
            known_fail=sum(0 in cell for cell in cells),
            unresolved=sum(0 not in cell and None in cell for cell in cells))
    summary["arm_totals"] = {}
    for arm in ARMS:
        values = list(scores[arm].values())
        summary["arm_totals"][arm] = dict(assigned=len(roster), valid=sum(v is not None for v in values),
                                          matches=values.count(1), failures=values.count(0),
                                          common_matches=sum(scores[arm][uid] for uid in roster
                                                             if all(scores[a].get(uid) is not None for a in ARMS)))
    summary["logical_judge_requests"] = len(jobs)
    summary["distinct_judge_requests"] = len(physical)
    atomic_json(private / "GRADES.json", dict(labels=labels, groups=groups, outcomes=details))
    atomic_json(private / "SUMMARY.json", summary)
    return summary
