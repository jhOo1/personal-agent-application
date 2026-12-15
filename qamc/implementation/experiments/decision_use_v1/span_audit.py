"""Recover original and revised letters by digest, then check factual overlap offline."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import letter_panel as panel
from paired_jobs import b, local_client
from confirmation_results import require
from qamc import factual_spans as spans
from support_results import load

LOCK = b.fill.sha([panel.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                 for f in (spans.__file__, __file__)]])


def audit(root, out):
    full = panel.lp.benchmark(root)
    rows, roster = full.dataset(root)
    ledger = load("letter_panel")
    require(ledger["version"] == panel.LOCK, "Writer changed")
    client = local_client(out)
    results = {}
    for r in ledger["rows"]:
        if r["origin"] == "unchanged":
            continue
        i, k = r["i"], r["draw"]
        row, case = rows[i], roster[i]
        _, task, records, _ = full.public(row["prompt"])
        label = f"{i:03d}-QAMC-{k}"
        draft, scores = panel.original(root, label, case, k)
        require(panel.encode(scores["scores"]) == r["original"], "Wrong original")
        request = panel.lp.editor_wire(task["query"], draft, panel.lp.author_cues(records), "brief")
        spec = panel.joint.joint_request(full, row, request)
        if r["origin"] == "pilot":
            sub, slot, stem = panel.joint.NAME, label, label
        elif r["origin"] == "first":
            sub, stem = panel.extension.NAME, "together_" + label
            slot = sub + "/" + stem
        else:
            sub, stem = panel.NAME, label
            slot = sub + "/" + label
        edited = panel.joint.editor(client, slot, spec)
        saved = json.loads((out / sub / (stem + ".json")).read_bytes())
        require(saved["answer"] == b.fill.sha(edited), "Edited answer changed")
        fields, grade = panel.lp.judge(full, row, edited, client)
        require(len(fields) == 6 and panel.encode(grade) == r["final"], "Grade drift")
        lost = spans.removed(task, draft, edited)
        require(spans.deliver(task, draft, edited) == (draft if any(lost) else edited),
                "Mismatched fallback")
        results[f"{i}-{k}"] = list(lost)
    require(len(results) == 234, "Editor scope changed")
    return dict(version=LOCK, counts=results)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--save", type=Path)
    p = parser.parse_args()
    result = audit(p.root, p.out)
    print(LOCK, b.fill.sha(result["counts"]), len(result["counts"]))
    if p.save:
        b.fill.save(p.save, result)
