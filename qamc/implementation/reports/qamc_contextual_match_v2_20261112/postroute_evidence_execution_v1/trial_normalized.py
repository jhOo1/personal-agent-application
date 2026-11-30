"""Score only newly changed Actor inputs after normalizing the retained review replies."""

import argparse
import json
from pathlib import Path

from normalize_receipts import normalize
from qamc.common import sha
import trial_postroute as strict

HERE = Path(__file__).resolve().parent
OLD_RUN, OLD_PRIVATE = strict.RUN, strict.PRIVATE
RUN = OLD_RUN.with_name(OLD_RUN.name + "_normalized")
PRIVATE = RUN / "private"
RECONCILE = strict.reconcile


def tolerant(method, raw, task, history, previous):
    try:
        return RECONCILE(method, raw, task, history, previous)
    except (TypeError, ValueError, KeyError):
        cleaned, ignored = normalize(method, raw, history, previous)
        candidate, stats = RECONCILE(method, cleaned, task, history, previous)
        return candidate, {**stats, "normalized": ignored}


def prepare():
    original, parent = strict.inputs()
    first = strict.read(OLD_PRIVATE / "RESULTS.json")
    ledger = {r["request_sha256"]: r for r in first["ledger"] if r["unit"]["stage"] == "Review"}
    responses, expected = {}, {}
    for entry in original["rows"]:
        for method, request in entry["review_requests"].items():
            expected[entry["card"]["uid"], method] = sha(request)
    for record in (OLD_RUN / "Review/visible").glob("*/record.json"):
        receipt = strict.read(record)
        unit = receipt["unit"]
        key = unit["root_id"], unit["method"]
        digest = receipt["request_sha256"]
        if digest != expected[key] or ledger.get(digest) != receipt:
            raise ValueError("review receipt differs from the initial physical request")
        answer = strict.read(record.with_name("response.json"))["answer"] if receipt["status"] == "OK" else None
        responses[key] = {"status": receipt["status"], "answer": answer, "request_sha256": digest}
    if responses.keys() != expected.keys():
        raise ValueError("the normalized comparison cannot issue a missing review")
    import_caps = {**strict.CAP, "Review": 0}
    plan = {**original, "review_source": sha(responses_as_list(responses)),
            "strict_result_sha256": sha((OLD_PRIVATE / "RESULTS.json").read_bytes()),
            "normalization_code": sha((HERE / "normalize_receipts.py").read_bytes()),
            "normalization_protocol": sha((HERE / "NORMALIZATION_PROTOCOL.md").read_bytes()),
            "runner": sha(Path(__file__).read_bytes()),
            "physical_caps": import_caps}
    return plan, {"rows": parent["rows"] + first["rows"]}, responses


def responses_as_list(responses):
    return [[*key, responses[key]] for key in sorted(responses)]


def execute(plan, saved, reviews, live):
    direct = strict.ENGINE.stage

    def stage(name, jobs, identity, execute_live, ledger, cache=None):
        if name != "Review":
            return direct(name, jobs, identity, execute_live, ledger, cache)
        if jobs.keys() != reviews.keys() or any(
            sha(request) != reviews[key]["request_sha256"] for key, request in jobs.items()
        ):
            raise ValueError("refusing to dispatch a changed review request")
        return reviews

    strict.RUN, strict.PRIVATE, strict.CAP = RUN, PRIVATE, plan["physical_caps"]
    strict.ENGINE.stage, strict.reconcile = stage, tolerant
    return strict.run(plan, saved, live)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "check", "run", "report", "replay"))
    args = parser.parse_args()
    plan, saved, expected = prepare()
    registered = PRIVATE / "FROZEN.json"
    if args.action == "freeze":
        strict.PROBE.freeze(registered, plan)
    elif plan != strict.read(registered):
        raise ValueError("normalization pin changed")
    if args.action in ("freeze", "check"):
        result = {"plan_sha256": sha(plan), "roots": len(plan["rows"]), "retained_reviews": len(expected),
                  "calls": 0, "caps": plan["physical_caps"]}
    else:
        outputs = strict.read(PRIVATE / "RESULTS.json") if args.action == "report" else execute(
            plan, saved, expected, args.action == "run")
        result = strict.summary(plan, outputs)
    print(json.dumps(result, sort_keys=True, indent=2))
