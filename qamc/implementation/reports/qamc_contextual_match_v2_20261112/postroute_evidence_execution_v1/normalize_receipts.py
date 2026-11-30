"""Replay existing evidence reviews with locally independent execution of inert edits."""

from collections import Counter
import json
from pathlib import Path

from postroute import action_items, fields, reconcile
from qamc.common import parse_object, sha


def normalize(method, raw, history, previous):
    """Preserve semantic edits while dropping redundant or out-of-scope operations."""
    data = parse_object(raw)
    sources = {r["memory_id"]: r["text"] for r in history}
    uses = previous["uses"]
    ignored = Counter()
    if method == "TYPED":
        additions, drops, notes = ("required", "unscoped", "express")
    elif method == "GENERIC":
        additions, drops, notes = ("add", "drop", "notes")
    else:
        raise ValueError("unknown review method")
    fields(data, (additions, drops, notes))

    # Validate every witness before any normalization; do not recover fabricated text.
    original_drop = action_items(data[drops], ("source", "lane", "quote"), sources)
    retained_drop = [x for x in original_drop if x["source"] in uses.get(x["lane"], ())]
    ignored["already_absent_drop"] = len(original_drop) - len(retained_drop)
    data[drops] = retained_drop

    # Preserve the first action note per source in order. A duplicate contains no
    # additional source admission; the surviving text is not rewritten.
    notes_out, seen = [], set()
    for item in data[notes]:
        action_items([item], ("source", "quote", "apply"), sources)
        source = item["source"]
        if method == "TYPED" and source not in uses.get("expression", ()):
            ignored["outside_expression"] += 1
        elif source in seen:
            ignored["repeated_note"] += 1
        else:
            notes_out.append(item)
            seen.add(source)
    data[notes] = notes_out
    return json.dumps(data, ensure_ascii=False), dict(ignored)


def audit(run):
    plan = json.loads((run / "private/FROZEN.json").read_bytes())
    cards = {row["card"]["uid"]: row for row in plan["rows"]}
    groups = {}
    for path in (run / "Review/visible").glob("*/record.json"):
        receipt = json.loads(path.read_bytes())
        uid, method = receipt["unit"]["root_id"], receipt["unit"]["method"]
        old = cards[uid]
        card = old["card"]
        group = groups.setdefault(card["domain"], {}).setdefault(method, Counter())
        group["assigned"] += 1
        if receipt["status"] != "OK":
            group["transport_unavailable"] += 1
            continue
        raw = json.loads(path.with_name("response.json").read_bytes())["answer"]
        args = (card["task"], card["sources"], old["previous_packet"])
        try:
            packet, _ = reconcile(method, raw, *args)
            group["valid_strict"] += 1
            if packet != old["previous_packet"]:
                group["changed_strict"] += 1
            continue
        except (TypeError, ValueError, KeyError):
            pass
        try:
            cleaned, operations = normalize(method, raw, card["sources"], old["previous_packet"])
            packet, stat = reconcile(method, cleaned, *args)
        except (TypeError, ValueError, KeyError):
            group["still_invalid"] += 1
            continue
        group.update(operations)
        group["recovered"] += 1
        if packet != old["previous_packet"]:
            group["recovered_and_changes_input"] += 1
        group["recovered_adds"] += len(stat["add"])
        group["recovered_drops"] += len(stat["drop"])
        group["recovered_notes"] += stat["notes"]
    assert sum(x["assigned"] for group in groups.values() for x in group.values()) == 2 * len(cards)
    return {"groups": groups, "frozen_results_sha256": sha((run / "private/FROZEN.json").read_bytes()),
            "new_calls": 0}


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    args = cli.parse_args()
    print(json.dumps(audit(args.run), sort_keys=True, indent=2))
