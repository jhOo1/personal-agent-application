"""Locate remaining errors using original per-attribute ratings, with no network calls."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

if __name__ == "__main__" and sys.flags.isolated:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from confirmation_results import require
from letter_panel_results import LOCK, validate
from support_results import load


def signals(row):
    return [row["brevity"], row["emphasis"], row.get("tone")]


def recover(root, out):
    """The private replay and the public checks are deliberately separate."""
    import letter_panel as p
    require(p.LOCK == LOCK, "Policy changed")
    full = p.lp.benchmark(root)
    index, jobs, cases = p.panel(root, out, full)
    client = p.local_client(out)
    result = []
    for label, r in index.items():
        origin = r["origin"]
        if origin == "unchanged":
            continue
        if origin == "extension":
            row, spec = cases[label]
            cached = json.loads((out / p.NAME / (label + ".json")).read_bytes())
            require(cached["input"] == jobs[label] and cached["policy"] == p.FINGERPRINT, "Stale case")
            draft = p.joint.editor(client, p.NAME + "/" + label, spec)
            fields, metrics = p.lp.judge(full, row, draft, client)
            require(len(fields) == 6 and p.encode(metrics) == cached["scores"] and
                    p.b.fill.sha(draft) == cached["answer"], "Mismatched decision")
            scores = p.joint.summary(draft, fields, metrics, row["preference_attribute"])
        else:
            file, key = ((out / p.joint.NAME / (label + ".json"), "scores") if origin == "pilot"
                         else (out / p.extension.NAME / ("together_" + label + ".json"), "summary"))
            scores = json.loads(file.read_bytes())[key]
        result.append(dict(i=r["i"], draw=r["draw"], style=signals(scores)))
    return dict(parent=LOCK, order=["brevity", "emphasis", "tone"], rows=result)


def report(ledger):
    rows = validate(load("letter_panel"))
    require(ledger["parent"] == LOCK and ledger["order"] == ["brevity", "emphasis", "tone"],
            "Rating key changed")
    edits = {(r["i"], r["draw"]): r["style"] for r in ledger["rows"]}
    roster = {(r["i"], r["draw"]) for r in rows if r["origin"] != "unchanged"}
    require(len(ledger["rows"]) == 234 and set(edits) == roster, "Unpaired edit")
    initial = {r["i"]: signals(r["results"]["together"]) for r in load("joint_edit")["cases"]}
    initial.update({r["i"]: signals(r["together"]) for r in load("letter_extend")["cases"]})
    out = {}
    for profile, n in ((1, 2), (7, 3)):
        counts = Counter()
        assignments = set()
        for r in rows:
            if r["profile"] != profile:
                continue
            style = edits[r["i"], r["draw"]]
            if r["draw"] == 1:
                require(style == initial[r["i"]], "Earlier style rating changed")
            passed, c, applied, wrong, yes, _ = r["final"]
            require(len(style) == 3 and yes == n and style[n:] == [None] * (3-n)
                    and all(type(v) is int and v in (0, 1) for v in style[:n])
                    and sum(style[:n]) == applied, "Inconsistent style fields")
            counts["n"] += 1
            if passed:
                counts["joint"] += 1
            elif applied == yes and wrong == 0:
                counts["content_only"] += 1
                assignments.add(r["task"])
                counts["previously_complete"] += int(r["original"][1] == 5)
            elif c == 5 and not wrong and yes - applied == 1:
                counts["only_" + ledger["order"][style.index(0)]] += 1
            else:
                counts["other"] += 1
        require(counts["n"] == 117, "Missing profile")
        counts["content_only_tasks"] = len(assignments)
        out[str(profile)] = dict(counts)
    return out


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--recover", nargs=2, type=Path, metavar=("ROOT", "OUT"))
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.recover:
        data = recover(*(p.resolve() for p in args.recover))
        data["totals"] = report(data)
        if args.save:
            args.save.write_text(json.dumps(data, separators=(",", ":")).replace('},{"i":', '},\n{"i":')
                                 + "\n", encoding="utf-8")
    else:
        data = load("letter_residual")
        require(report(data) == data["totals"], "Residual counts changed")
    print(data["totals"])
