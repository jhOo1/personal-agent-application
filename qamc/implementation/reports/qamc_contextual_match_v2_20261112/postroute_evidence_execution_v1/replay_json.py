"""Verify stored outcomes after normalizing Python tuples to their JSON representation."""

import argparse
import json

import trial_normalized as normalized
import trial_postroute as strict


def json_reconciler(reconcile):
    def wrapped(*args, **kwargs):
        packet, stats = reconcile(*args, **kwargs)
        return packet, json.loads(json.dumps(stats))
    return wrapped


def strict_replay():
    plan, parent = strict.inputs()
    if plan != strict.read(strict.PRIVATE / "FROZEN.json"):
        raise ValueError("strict registration changed")
    strict.reconcile = json_reconciler(strict.reconcile)
    return strict.summary(plan, strict.run(plan, parent, False))


def normalized_replay():
    plan, archives, reviews = normalized.prepare()
    if plan != strict.read(normalized.PRIVATE / "FROZEN.json"):
        raise ValueError("normalized registration changed")
    normalized.tolerant = json_reconciler(normalized.tolerant)
    return strict.summary(plan, normalized.execute(plan, archives, reviews, False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=("strict", "normalized"))
    args = parser.parse_args()
    data = strict_replay() if args.variant == "strict" else normalized_replay()
    print(json.dumps(data, indent=2, sort_keys=True))
