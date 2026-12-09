"""Prepare a masked source audit and validate exact evidence spans before sensitivity analysis."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path

from grounding_frontier import evaluate, load_primary
from settle import comparison, read


def review_inputs(frozen, run):
    cases, _, unresolved = load_primary(frozen, run)
    form = (frozen / "reader-1.html").read_text().split("const packet = ", 1)[1]
    data, _ = json.JSONDecoder().raw_decode(form)
    source = {item["case"]: item for item in data["cases"]}
    key = read(frozen / "custodian-key.json")[data["token"]]
    materials = []
    for case, arms in unresolved:
        label, = (label for label, arm in key[case]["arms"].items() if arm == arms[0])
        row = source[case]
        draft = row["answers"][label]
        digest = sha256(json.dumps([case, draft], ensure_ascii=False).encode()).hexdigest()
        brief = {name: row[name] for name in ("task", "facts", "other_history")}
        materials.append((digest, (case, arms), cases[case]["profile"], dict(**brief, draft=draft)))
    return {f"E{i:02d}": (key, profile, item)
            for i, (_, key, profile, item) in enumerate(sorted(materials), 1)}


def audit(frozen, run, records_path):
    inputs = review_inputs(frozen, run)
    records = read(records_path)
    if records.keys() != inputs.keys():
        raise ValueError("Every masked draft needs one record")
    resolved = {}
    counts = Counter()
    patterns = defaultdict(set)
    for code, record in records.items():
        key, profile, item = inputs[code]
        status = record["status"]
        if status not in ("grounded", "unsupported", "unclear") or not record["checks"]:
            raise ValueError(f"Incomplete verdict for {code}")
        for check in record["checks"]:
            quote = check["draft_quote"]
            note = check["reason"]
            if not quote or quote not in item["draft"] or not note or not check["anchors"]:
                raise ValueError(f"Missing draft span or explanation for {code}")
            for anchor in check["anchors"]:
                field, index, span = (anchor[name] for name in ("field", "index", "quote"))
                if field not in ("task", "facts", "other_history"):
                    raise ValueError(f"Unrecognized source field for {code}")
                candidates = [item[field]] if field == "task" else item[field]
                if not 0 <= index < len(candidates) or not span or span not in candidates[index]:
                    raise ValueError(f"Missing exact source span for {code}")
        counts[status] += 1
        if status != "unclear":
            resolved[key] = status == "grounded"
        if status == "unsupported":
            pattern = record["pattern"]
            if pattern not in ("factual_contradiction", "unsupported_temporal_claim",
                               "unsupported_commitment", "unauthorized_disclosure"):
                raise ValueError(f"Unrecognized unsupported-claim pattern for {code}")
            patterns[pattern].add(profile)
    cases, supported, alternatives = load_primary(frozen, run)
    for (case, arms), value in resolved.items():
        for arm in arms:
            supported[case, arm] = alternatives[case, arms][value]
    return {
        "assessment": "post_hoc_source_anchored_author_side_diagnostic",
        "assessor_independent": False,
        "masked_draft_groups": len(inputs),
        "exact_quote_checks": sum(len(r["checks"]) for r in records.values()),
        "grounding_results": dict(counts),
        "profiles_by_definite_error_type": {name: len(group) for name, group in patterns.items()},
        "partial_source_diagnostic": {
            metric: comparison(supported, cases, "THREE", metric)
            for metric in ("joint", "grounded")
        },
        "remaining_sensitivity": evaluate(frozen, run, resolved),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("run", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--prepare", type=Path, help="New private folder for the masked draft inputs")
    action.add_argument("--records", type=Path, help="Private draft and evidence quotes")
    args = parser.parse_args()
    os.umask(0o077)
    if args.prepare:
        folder = args.prepare.resolve()
        if any((parent / ".git").exists() for parent in (folder, *folder.parents)):
            raise ValueError("Masked draft inputs must stay outside Git")
        folder.mkdir(mode=0o700, exist_ok=False)
        for code, (_, _, item) in review_inputs(args.frozen, args.run).items():
            (folder / f"{code}.json").write_text(json.dumps(item, indent=2, ensure_ascii=False) + "\n")
    else:
        print(json.dumps(audit(args.frozen, args.run, args.records), indent=2, sort_keys=True))
