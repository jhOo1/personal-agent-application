"""Freeze authorized RPEval coordinates after rechecking the metadata-only screen."""
import json
from pathlib import Path
import inventory


def freeze(root, out):
    inventory.ROOT = root.resolve()
    inventory.REPORTS = inventory.ROOT / "reports" / inventory.HERE.parent.name
    inventory.RUNS = inventory.ROOT / "runs" / inventory.HERE.parent.name
    reference = inventory.read(inventory.HERE / "COUNTS.json")
    selected = {}
    audit = inventory.main(capture_rpe=selected)
    for field in ("catalog_digest", "exposure_index_digest", "reservation_digest", "retained_digest"):
        if audit[field] != reference[field]:
            raise ValueError(f"Changed inventory {field}")
    capacity = audit["summary"]["reserved_after_development_transfer"]["rpeval"]["pairing_capacity"]
    if json.loads(json.dumps(capacity)) != inventory.read(inventory.HERE / "PAIR_CAPACITY.json")["capacity"] or len(selected) != 88:
        raise ValueError(f"Changed roster capacity: {capacity}")
    out.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (out / "ROSTER.json").open("x") as f:
        json.dump(selected, f, sort_keys=True)
    print("Reconciled", len(selected), "assignments across", capacity["distinct_query_fact_keys"], "groups")


if __name__ == "__main__":
    import sys
    freeze(Path(sys.argv[1]), Path(sys.argv[2]))
