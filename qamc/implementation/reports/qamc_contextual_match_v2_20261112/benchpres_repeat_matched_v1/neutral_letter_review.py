"""Prepare anonymous same-task letters for a focused review of neutral perspective."""
from pathlib import Path
import json
import sys

from external_only_letters import errors
from recipient_select import inventory, run, sha
from token_limited_pool import compare


def prepare(dest):
    pairs = []
    compare(pairs)
    targets = [(gate[0]["uid"], attr) for gate, _ in pairs
               for kind, attr in set.intersection(*(errors(r) for r in gate))
               if kind == "omission" and "neutral perspective" in attr.casefold()]
    (uid, attr), = targets
    manifest = run.read(run.RUN / "PLAN_PRIVATE.json")
    case, = [c for c in manifest["cases"] if c["uid"] == uid and not c["independent_confirmation"]]
    rows, _ = inventory()
    rows = sorted((r for r in rows if r["uid"] == uid), key=lambda r: sha(r["answer"]))
    assert len(rows) == len({r["answer"] for r in rows}) == 6
    packet = dict(task=run.prior.base.task_for(case).query, preference=attr, letters={})
    key = {}
    for i, row in enumerate(rows):
        alias = chr(ord("A") + i)
        packet["letters"][alias] = row["answer"]
        target, = [a for a in row["attributes"] if a["attribute"] == attr and a["appropriate"]]
        key[alias] = [row["method"], row["draw"], target["follow"], sorted(kind for kind, _ in errors(row))]
    dest.mkdir(mode=0o700, exist_ok=False)
    for name, data in (("letters", packet), ("coordinator", key)):
        (dest / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
