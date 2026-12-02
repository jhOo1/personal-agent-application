"""Replay archived ACTION preparations offline. Print only aggregate counts.

Run with python -B audit_briefs.py. Recipient, task, quote and source identifiers
are never emitted. Rows that cannot satisfy the frozen contract are discarded.
"""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUN = REPO / "runs" / HERE.parent.name / HERE.name
STAGE = "LetterPreparation"
sys.path.insert(0, str(REPO / "src"))

from qamc.common import parse_object, sha
from delivery_contract import ROLES, as_notes, authorized_text, final_wire, preparation


def require(test, explanation):
    if not test:
        raise ValueError(explanation)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_row(packet, row):
    """Identify the first failing row rule using the original source location only."""
    if not isinstance(row, dict) or set(row) != {"basis", "role", "brief"}:
        return "row_schema"
    role, brief, basis = row["role"], row["brief"], row["basis"]
    if role not in ROLES:
        return "role"
    if not isinstance(brief, str) or not brief.strip() or len(brief) > 200:
        return "brief_text"
    if not isinstance(basis, dict) or set(basis) != {"kind", "key", "quote"} or not all(
        isinstance(value, str) for value in basis.values()
    ):
        return "basis_schema"
    quote = basis["quote"]
    if not quote.strip() or len(quote) > 160:
        return "quote_text"
    try:
        source = authorized_text(packet, basis["kind"], basis["key"])
    except ValueError:
        return "unavailable_source"
    if quote not in source:
        return "quote_mismatch"
    if role == "REQUEST" and basis["kind"] not in ("TASK", "CONTEXT"):
        return "request_source"
    return None


def repair(packet, receipt):
    """Keep the first valid REQUEST and whole original rows that fit, in order."""
    # A malformed envelope and a failed draw fall back to the unchanged writer.
    if receipt["status"] != "OK":
        return None, None
    try:
        envelope = parse_object(receipt["answer"])
    except ValueError:
        return None, None
    if set(envelope) != {"actions"} or not isinstance(envelope["actions"], list) or not 1 <= len(envelope["actions"]) <= 8:
        return None, None

    seen = set()
    eligible = []
    failures = Counter()
    for i, row in enumerate(envelope["actions"]):
        reason = validate_row(packet, row)
        if reason:
            failures[reason] += 1
            continue
        key = (row["role"], row["basis"]["quote"])
        if key in seen:
            failures["duplicate"] += 1
            continue
        seen.add(key)
        note = f"{row['role']}. {row['brief']} Evidence: {row['basis']['quote']}"
        eligible.append((i, row, len(note)))

    requests = [item for item in eligible if item[1]["role"] == "REQUEST"]
    counts = dict(input_rows=len(envelope["actions"]), eligible=len(eligible), requests=len(requests),
                  rejected=failures, budget_dropped=0, no_request_dropped=0)
    if not requests:
        counts["no_request_dropped"] = len(eligible)
        return None, counts
    anchor, _, cost = requests[0]
    left = 1200 - cost
    keep = {anchor}
    for i, _, size in eligible:
        if i != anchor and size <= left:
            keep.add(i)
            left -= size
    counts["budget_dropped"] = len(eligible) - len(keep)
    kept = [row for i, row, _ in eligible if i in keep]
    validated = as_notes(packet, {"status": "OK", "answer": json.dumps({"actions": kept})}, "ACTION")
    return validated, counts


def audit():
    private = RUN / "private"
    pin = read(private / "WRITING_PIN.json")
    settled = read(private / "WRITING_SETTLED.json")
    manifest = read(private / f"{STAGE}_MANIFEST.json")
    freeze = sha(pin)
    require(freeze == settled["freeze"] == read(HERE / "WRITING_REGISTRATION.json")["freeze"]
            == manifest["protocol"]["registration"], "Writing registration mismatch")
    require(pin["files"]["delivery_contract.py"] == sha((HERE / "delivery_contract.py").read_bytes()),
            "Original validation contract changed")
    roster = set(pin["cards"])
    assigned = {entry["unit"]["root_id"]: entry for entry in manifest["units"] if entry["unit"]["method"] == "ACTION"}
    terminal = {row["uid"]: row for row in settled["rows"] if row["method"] == "ACTION"}
    ledger = {row["unit"]["root_id"]: row for row in settled["ledger"]
              if row["unit"]["stage"] == STAGE and row["unit"]["method"] == "ACTION"}
    for items, selected in ((manifest["units"], assigned), (settled["rows"], terminal)):
        require(len(items) == 62 and len(selected) == 31, "Unexpected roster size")
    require(roster == assigned.keys() == terminal.keys() == ledger.keys(), "Missing ACTION assignment")

    first, row_reasons, letter_reasons, totals, split = Counter(), Counter(), Counter(), Counter(), {}
    observed = set()
    for location in sorted((RUN / STAGE / "visible").glob("*/record.json")):
        record = read(location)
        unit = record["unit"]
        if unit["method"] != "ACTION":
            continue
        uid = unit["root_id"]
        require(uid in assigned and uid not in observed and unit["stage"] == STAGE, "Unexpected physical draw")
        observed.add(uid)
        wire = read(location.with_name("request.json"))
        writer = pin["cards"][uid]["dynamic_wire"]
        require(assigned[uid] == {"request": wire, "unit": unit} and wire == preparation(writer, "ACTION")
                and record == ledger[uid] and record["reference_config_sha256"] == pin["service"]
                and record["request_sha256"] == sha(wire) == pin["views"][uid]["planning"]["ACTION"]
                and unit["protocol_sha256"] == sha(manifest["protocol"]), "Unbound preparation")
        receipt = dict(status=record["status"], answer=read(location.with_name("response.json"))["answer"])
        require(receipt["status"] == "OK", "Missing successful preparation")
        packet = json.loads(wire["messages"][1]["content"])
        try:
            original = as_notes(packet, receipt, "ACTION")
        except ValueError as error:
            original = None
            first[str(error)] += 1
        slot = terminal[uid]
        require(slot["compiled_brief"] == original and slot["brief_status"] == (
            "OK" if original is not None else "INVALID_WRITING_BRIEF") and
            slot["actor_request_sha256"] == sha(final_wire(writer, original)), "Original delivery changed")
        candidate, info = repair(packet, receipt)
        require(info is not None, "Unrecognized envelope in archived run")
        if original is not None:
            require(candidate == original, "Originally admitted brief changed")
        phase = "originally_admitted" if original is not None else "originally_rejected"
        group = split.setdefault(phase, Counter())
        for summary in (totals, group):
            summary["letters"] += 1
            for key in ("input_rows", "eligible", "requests", "budget_dropped", "no_request_dropped"):
                summary[key] += info[key]
            summary["with_eligible_request"] += bool(info["requests"])
            summary["delivered_briefs"] += candidate is not None
            summary["delivered_rows"] += len(candidate or [])
            summary["letters_with_budget_drops"] += bool(info["budget_dropped"])
        row_reasons.update(info["rejected"])
        letter_reasons.update(info["rejected"].keys())

    require(observed == roster, "Incomplete receipt census")
    require(sum(row_reasons.values()) + totals["eligible"] == totals["input_rows"] and
            totals["eligible"] == totals["delivered_rows"] + totals["budget_dropped"] + totals["no_request_dropped"],
            "Rows do not reconcile")
    return {"registration": freeze, "offline_model_calls": 0,
            "original_first_rejection_by_letter": first, "first_rejection_by_row": row_reasons,
            "letters_with_any_row_rejection_by_reason": letter_reasons, "all": totals, "by_original_status": split}


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
