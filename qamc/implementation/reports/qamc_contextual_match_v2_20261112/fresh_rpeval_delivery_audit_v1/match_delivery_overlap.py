"""Cross-tab the frozen Match margins with the new task-delivery judgments."""
from collections import Counter
import json
from pathlib import Path
import sys

from trial import TRACKS, VIEWS, enrollment, make_jobs, parse_object, read, validate
from qamc.common import sha


def archived_grades(run, cards):
    old = run / "integrated_fresh_rpeval_v1/private"
    pin = read(old / "FROZEN.json")
    answer_scores = read(old / "RESULT.json")["rows"]
    result = {}
    for (uid, digest), row in zip(pin["cases"], answer_scores, strict=True):
        if sha(cards[uid]) != digest or row["positions"] != cards[uid]["positions"]:
            raise ValueError("Original paired Match record is inconsistent")
        result[uid] = row["scores"]
    return result


def audited_receipts(view_run, view, configuration, cards, answers, registration):
    jobs, orders = make_jobs(cards, answers, *configuration)
    if sha(list(jobs.values())) != registration["wires"][view]:
        raise ValueError("Audit request assignment changed")
    physical = {}
    for path in (view_run / view / "visible").glob("*/record.json"):
        record = read(path)
        request = read(path.with_name("request.json"))
        if record["request_sha256"] != sha(request):
            raise ValueError("Audit request hash changed")
        if record["reference_config_sha256"] != registration["service"]:
            raise ValueError("Audit service changed")
        if record["status"] == "OK":
            record["answer"] = read(path.with_name("response.json"))["answer"]
        identity = record["unit"]["root_id"], record["request_sha256"]
        if identity in physical:
            raise ValueError("Duplicate physical receipt")
        physical[identity] = record
    positions = Counter()
    for record in physical.values():
        if record["status"] != "OK":
            positions[record["status"]] += 1
            continue
        try:
            value = parse_object(record["answer"])["winner"]
            positions[value if value in {"A", "B", "TIE"} else "invalid"] += 1
        except (KeyError, TypeError, ValueError):
            positions["invalid"] += 1
    reviews = {
        (uid, label): validate(physical[uid, sha(wire)], uid, orders[uid, label], answers)
        for (uid, label), wire in jobs.items()
    }
    return reviews, positions


def compare(root, view_root):
    cards, answers, _ = enrollment(root)
    archive = archived_grades(root, cards)
    registered = read(view_root / "private/FROZEN.json")
    final = read(view_root / "private/RESULT.json")["rows"]
    result = {}
    for view, configuration in VIEWS.items():
        judgments, positions = audited_receipts(view_root, view, configuration, cards, answers, registered)
        rows, outcomes = {}, {}
        for uid, card in cards.items():
            pair = [judgments[uid, label] for label in ("forward", "reversed")]
            rows[uid] = {"stratum": card["stratum"], "orders": pair}
            if any(cell["review"] != "OK" for cell in pair):
                outcomes[uid] = "missing_review"
            elif pair[0]["winner"] != pair[1]["winner"]:
                outcomes[uid] = "order_disagreement"
            else:
                outcomes[uid] = pair[0]["winner"]
        if sorted(rows.values(), key=lambda x: json.dumps(x, sort_keys=True)) != final[view]:
            raise ValueError("Settled review does not match the physical receipts")
        result[view] = {"raw_display_positions": positions}
        for track in TRACKS:
            table = {row: Counter() for row in ("QAMC", "TIE", "RP")}
            for uid, pair in archive.items():
                left, right = pair[track]
                match_winner = "QAMC" if left > right else "RP" if right > left else "TIE"
                table[match_winner][outcomes[uid]] += 1
            result[view][track] = table
    return result


if __name__ == "__main__":
    research = Path(sys.argv[1]).resolve()
    runs = research / "runs/qamc_contextual_match_v2_20261112"
    print(json.dumps(compare(runs, runs / "fresh_rpeval_delivery_audit_v1"), indent=2))
