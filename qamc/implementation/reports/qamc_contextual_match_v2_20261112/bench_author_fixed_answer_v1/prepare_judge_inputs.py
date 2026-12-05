"""Recover the private paired judge inputs from exposed receipts, without dispatch."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def digest(text):
    return sha256(text.encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def prepare(root):
    runs = root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = read(runs / "PLAN_PRIVATE.json")
    cases = {case["uid"]: case for case in plan["cases"]}
    if len(cases) != 48 or any(c["independent_confirmation"] for c in cases.values()):
        raise ValueError("Unexpected allocation")
    answers = {}
    for path in sorted(runs.glob("wave-*/generation/outputs/*.json")):
        row = read(path)
        if row["status"] != "OK":
            continue
        job = plan["generation"][path.stem]
        unit = row["unit"]
        wire = json.dumps(job["request"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if unit != job["unit"] or digest(wire) != row["request_sha256"]:
            raise ValueError("Generation identity changed")
        slot = unit["root_id"], unit["replicate"], unit["method"]
        if slot in answers or not row["answer"].strip():
            raise ValueError("Unexpected delivery")
        answers[slot] = row["answer"]

    pairs, queue, assignments = [], {}, []
    for uid, case in sorted(cases.items()):
        records = {}
        for kind in ("public", "evaluation"):
            record = read(root / case[kind + "_path"])
            if digest(json.dumps(record, ensure_ascii=False, sort_keys=True)) != case[kind + "_hash"]:
                raise ValueError("Task or attribute record changed")
            records[kind] = record
        attributes = records["evaluation"]["preference_attribute"]
        if len(attributes) != 5:
            raise ValueError("Unexpected attribute count")
        for draw in range(3):
            arms = ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY")
            if any((uid, draw, arm) not in answers for arm in arms):
                continue
            pair = [answers[uid, draw, arm] for arm in arms]
            pairs.append(dict(uid=uid, draw=draw, answers=list(map(digest, pair))))
            for arm, answer in zip(arms, pair):
                cells = [dict(preference=attribute, response=answer) for attribute in attributes]
                cells.append(dict(task=records["public"]["query"], response=answer))
                for position, cell in enumerate(cells):
                    key = digest(json.dumps(cell, ensure_ascii=False, sort_keys=True))
                    queue[key] = cell
                    assignments.append((uid, draw, arm, position, key))
    reference = read(Path(__file__).with_name("PANEL.json"))
    if digest(json.dumps(pairs, sort_keys=True)) != reference["ordered_answer_pair_manifest_sha256"]:
        raise ValueError("Frozen answer roster changed")
    counts = Counter("attribute" if "preference" in cell else "completeness" for cell in queue.values())
    return dict(sorted(queue.items())), assignments, dict(pairs=len(pairs), logical_cells=len(assignments),
        distinct_inputs=counts, method_and_draw_excluded_from_grader=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("research_root", type=Path)
    p.add_argument("--private-directory", type=Path)
    args = p.parse_args()
    queue, assignments, summary = prepare(args.research_root)
    if args.private_directory:
        args.private_directory.mkdir(mode=0o700, exist_ok=False)
        for name, data in (("grader_inputs", queue), ("coordinator_key", assignments)):
            (args.private_directory / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False))
    print(json.dumps(summary, indent=2))
