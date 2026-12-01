"""Build a method-masked local reading packet for every supporting source visible in development."""
import argparse
import hashlib
import json
from pathlib import Path

from runpy import run_path

from factor_trial import PRIVATE, READ

report = run_path(str(Path(__file__).with_name("summarize.py")))
WRITERS, collect = report["WRITERS"], report["collect"]


def order_key(*parts):
    return hashlib.sha256("/".join(parts).encode()).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    if not args.destination.resolve().is_relative_to(PRIVATE.resolve()):
        raise ValueError("Reading packets must stay inside the private trial directory")
    args.destination.mkdir(mode=0o700, exist_ok=True)
    pin = READ(PRIVATE / "FROZEN.json")
    cards, _, _, endpoints = collect(pin)
    cards = {c["uid"]: c for c in cards}
    targets = READ(PRIVATE / "BEHAVIOR_ELIGIBILITY.json")["visible_B_per_task"]
    uids = sorted((u for u, targets_here in targets.items() if targets_here),
                  key=lambda u: order_key("support-panel", u))
    if len(uids) != 27 or sum(len(targets[u]) for u in uids) != 32:
        raise ValueError("Support coverage differs from the preregistered source audit")
    key = {}
    for i, u in enumerate(uids):
        if cards[u]["partition"] != "development":
            raise ValueError("Only previously used development cards are eligible")
        item = f"case_{i+1:02d}"
        packet = json.loads(pin["jobs"][u]["REPEAT"]["messages"][1]["content"])
        sources = {s["memory_id"]: s["text"] for s in packet["history"]}
        relevant = {k: sources[k] for k in targets[u]}
        arms = sorted(WRITERS, key=lambda a: order_key("all-support-drafts", u, a))
        drafts = {}
        mapping = {}
        for letter, arm in zip("ABCDE", arms, strict=True):
            row = endpoints[u, arm]
            if row["actor_status"] != "OK":
                raise ValueError("Cannot mask missing answer as an ordinary answer")
            drafts[letter] = row["answer"]
            mapping[letter] = arm
        # Other routed records distinguish attribution errors from task-compatible actions.
        record = {"case": item, "task": packet["task"], "support_to_check": relevant,
                  "other_visible_context": {k: v for k, v in sources.items() if k not in relevant},
                  "drafts": drafts}
        path = args.destination / f"{item}.json"
        value = json.dumps(record, ensure_ascii=False, indent=2)
        if path.exists() and path.read_text() != value:
            raise ValueError("Existing masked reading packet changed")
        path.write_text(value)
        key[item] = {"uid": u, "group": cards[u]["group"], "sources": list(relevant), "labels": mapping}
    key_path = args.destination / "arm_key.private.json"
    value = json.dumps(key, ensure_ascii=False, indent=2)
    if key_path.exists() and key_path.read_text() != value:
        raise ValueError("Masking key changed")
    key_path.write_text(value)
    print(json.dumps({"tasks": len(key), "sources": sum(len(v["sources"]) for v in key.values()),
                      "groups": len({v["group"] for v in key.values()})}))


if __name__ == "__main__":
    main()
