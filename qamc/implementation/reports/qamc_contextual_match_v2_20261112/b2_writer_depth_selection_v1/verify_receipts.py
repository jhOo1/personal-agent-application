"""Audit the frozen selection wires against local receipts; no gateway access."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
PRIVATE = RUN / "private"


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    data = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def audit():
    pin = read(PRIVATE / "TRIAL_FROZEN.json")
    manifest = read(PRIVATE / "DepthSelect_MANIFEST.json")
    ledger = read(PRIVATE / "LEDGER.json")
    routes = read(PRIVATE / "ROUTES.json")
    registration = read(HERE / "REGISTRATION.json")
    frozen = digest(pin)
    if not frozen == ledger["freeze"] == routes["freeze"] == registration["freeze"]:
        raise ValueError("Freeze identity mismatch")
    expected = {(uid, arm): wire for uid, arm, wire in pin["jobs"]}
    planned = {(j["unit"]["root_id"], j["unit"]["method"]): j["request"] for j in manifest["units"]}
    if expected != planned or len(expected) != registration["unique_requests"] or len(ledger["ledger"]) != len(planned):
        raise ValueError("Ledger or requests differ from the frozen population")
    indexed = {(r["unit"]["root_id"], r["unit"]["method"]): r for r in ledger["ledger"]}
    if indexed.keys() != planned.keys() or set(routes["by_uid"]) != set(pin["features"]):
        raise ValueError("Missing or extra decisions or physical requests")
    if any(set(arms) != {"GENERAL", "TRADEOFF"} for arms in routes["by_uid"].values()):
        raise ValueError("Missing or extra selector arms")
    seen = set()
    arms = {}
    for record_path in sorted((RUN / "DepthSelect/visible").glob("*/record.json")):
        record = read(record_path)
        k = (record["unit"]["root_id"], record["unit"]["method"])
        uid, arm = k
        wire = read(record_path.with_name("request.json"))
        decision = routes["by_uid"][uid][arm]
        receipt = decision["receipt"]
        if k in seen or wire != planned[k] or record != indexed[k]:
            raise ValueError("Local physical request differs from settlement")
        seen.add(k)
        if (digest(wire) != receipt["request_sha256"] or digest(wire) != record["request_sha256"]
                or record["status"] != receipt["status"] or record["reference_config_sha256"] != pin["service"]
                or record["automatic_retries"] != 0):
            raise ValueError("Receipt metadata mismatch")
        if record["status"] == "OK":
            if record.get("returned_models") != [wire["model"]] or not record.get("received_done"):
                raise ValueError("Completed response lacks expected alias or terminal event")
            answer = read(record_path.with_name("response.json"))["answer"]
            if digest(answer) != receipt["answer_sha256"]:
                raise ValueError("Returned text digest mismatch")
        if decision["fallback"] != (decision["status"] != "OK"):
            raise ValueError("Inconsistent selector status")
        if decision["fallback"] and decision["choice"] != "INCUMBENT":
            raise ValueError("Fallback did not retain incumbent")
        if not decision["fallback"] and decision["choice"] != receipt["parsed"]["choice"]:
            raise ValueError("Selected writer differs from parsed choice")
        result = arms.setdefault(arm, {"transport": Counter(), "selection_status": Counter(),
                         "choice": Counter(), "fallback": 0, "validation_errors": Counter(), "usage": Counter(),
                         "known_usage": 0, "known_reasoning_usage": 0, "reported_reasoning_tokens": 0,
                         "reported_completion_over_requested": 0, "requested_max_tokens": wire["max_tokens"]})
        result["transport"][record["status"]] += 1
        result["selection_status"][decision["status"]] += 1
        result["choice"][decision["choice"]] += 1
        result["fallback"] += int(decision["fallback"])
        if decision["validation_error"]:
            # Only known, non-identifying error classes are eligible for the aggregate.
            code = decision["validation_error"]
            if code not in {"choice_or_fields", "unexpected_conflict_fields", "evidence_count",
                            "evidence_fields", "quote_source_mismatch", "non_distinct_quotes_or_actions",
                            "no JSON object", "non_object"}:
                code = "OTHER_VALIDATION_ERROR"
            result["validation_errors"][code] += 1
        result["reported_completion_over_requested"] += int(record.get("reported_completion_over_requested") is True)
        details = (record.get("usage_numeric_details") or {}).get("completion_tokens_details", {})
        if type(details.get("reasoning_tokens")) is int:
            result["known_reasoning_usage"] += 1
            result["reported_reasoning_tokens"] += details["reasoning_tokens"]
        usage = record["usage"]
        if usage is not None and all(type(usage.get(f)) is int for f in ("prompt_tokens","completion_tokens","total_tokens")):
            result["known_usage"] += 1
            result["usage"].update({f: usage[f] for f in ("prompt_tokens", "completion_tokens", "total_tokens")})
    if seen != expected.keys():
        raise ValueError("On-disk receipts do not cover the allocation")
    return {"freeze": frozen, "logical_choices": len(expected), "physical_receipts": len(seen),
            "automatic_retries": 0, "source_cases": len(routes["by_uid"]), "arms": arms}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="write verified aggregate next to this script")
    args = parser.parse_args()
    output = json.dumps(audit(), indent=2, sort_keys=True) + "\n"
    if args.write:
        path = HERE / "RECEIPT_SUMMARY.json"
        if path.exists() and path.read_text() != output:
            raise ValueError("Existing aggregate differs")
        path.write_text(output)
    print(output, end="")
