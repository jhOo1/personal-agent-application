"""Test the direct source-to-editor channel at fixed draft and review decisions."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

import controller_audit as audit
from confirmation_results import require
from paired_jobs import b, local_client, wire
from qamc import editor_scope, repair_router
from support_results import load


def decisions(c, key, case):
    view, records, draft, _, _ = case
    study = audit.trial.personal
    slot = study.NAME + "/" + key
    links = study.prior.read(c, slot, view, records, draft, "participant")
    info = study.rule.scope.audit(view, links)
    witness = (study.prior.witness(c, slot, view, records)
               if info["closed"] and info["missing"] else None)
    return dict(corrections=links, witness=witness)


def perturb(case, path, permissions):
    view, records, draft, proposals, link = case
    original = editor_scope.edit(*case, **permissions)
    require(original is not None, "Unauthorized edit")
    original_wire = wire(*original, 8192)
    fields = original[1].get("records", {})
    if path == "check":
        require(set(original[1]) == {"draft", "assignment", "focus", "check"}, "Leaked control field")
        _, before = repair_router.review(*case)
        require(before[1]["private_statement"] == link["quote"], "No private review")
    else:
        require(set(original[1]) == {"draft", "assignment", "records"} and fields,
                "No restored record")
    checks = Counter()
    for index, row in enumerate(records):
        tag = row["memory_id"]
        marker = "QAMC_TEST_RECORD_" + str(index)
        require(marker not in json.dumps(original_wire), "Marker collision")
        changed = list(records)
        changed[index] = dict(row, text=marker)
        cited = path == "check" and tag == link["source"]
        edited_link = dict(link, quote=marker) if cited else link
        alternative = view, changed, draft, proposals, edited_link
        endpoint = editor_scope.edit(*alternative, **permissions)
        require(endpoint is not None, "Permission changed")
        if cited:
            _, after = repair_router.review(*alternative)
            require(after[1]["private_statement"] == marker and before != after, "No reviewer change")
            old_source = view, changed, draft, proposals, link
            try:
                editor_scope.edit(*old_source, **permissions)
            except ValueError:
                checks["stale_blocked"] += 1
            else:
                raise ValueError("Stale private quotation accepted")
            removed = [m for m in records if m["memory_id"] != tag]
            require(editor_scope.edit(view, removed, draft, proposals, link, **permissions) is None,
                    "Review survived retraction")
            checks["retracted"] += 1
            checks["reviewer_changed"] += 1
        if tag in fields:
            expected = dict(original[1], records={**fields, tag: marker})
            require(wire(*endpoint, 8192) == wire(original[0], expected, 8192) != original_wire,
                    "Selected source did not change exactly one field")
            checks["selected_changed"] += 1
        else:
            require(wire(*endpoint, 8192) == original_wire, "Hidden source reached editor")
            checks["unchanged"] += 1
    return original_wire, checks


def verify(args):
    b.fill.bridges(args.root.resolve())
    cache = local_client(args.out)
    require(cache.api is None, "Offline test only")
    jobs, _ = audit.experiment.prepare(args)
    cases, _, _ = audit.trial.drafts(args)
    totals = {name: Counter() for name in ("personal", "check")}
    for k, (path, requests, *_) in jobs.items():
        case = cases[k][1]
        permissions = decisions(cache, k, case) if path == "personal" else dict(authorized=True)
        original, results = perturb(case, path, permissions)
        require(original == requests["flat" if path == "personal" else "generic"], "Changed endpoint")
        totals[path].update(results)
        totals[path]["drafts"] += 1
    require(totals["check"]["reviewer_changed"] == totals["check"]["stale_blocked"] ==
            totals["check"]["retracted"] == 133 and totals["personal"]["drafts"] == 27,
            "Incomplete coverage")
    return {p: dict(c) for p,c in totals.items()}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("root", "out", "assets"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    result = verify(args)
    if args.save:
        b.fill.save(args.save, result)
    else:
        require(result == load("editor_boundary"), "Different channel checks")
    print(result)
