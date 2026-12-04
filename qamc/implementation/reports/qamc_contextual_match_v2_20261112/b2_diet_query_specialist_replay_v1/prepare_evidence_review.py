"""Prepare an input-only first round from the local method-masked development packet."""
import argparse
import json
import os
from pathlib import Path

def prepare(source, destination):
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    if len(rows) != 56 or len({r["item"] for r in rows}) != len(rows):
        raise ValueError("Expected all 56 distinct readable fixed-writer assignments")
    tasks = []
    for row in rows:
        task = row["task"]
        if set(task) != {"query", "facts", "current_context"}:
            raise ValueError("Unexpected current-task fields")
        tasks.append({"item": row["item"], "task": task, "sources": row["sources"]})
    os.umask(0o077)
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    with (destination / "inputs.jsonl").open("x") as out:
        for task in tasks:
            print(json.dumps(task, ensure_ascii=False), file=out)
    (destination / "instructions.txt").write_text(
        "For each item record the requested deliverable and the current and historical evidence "
        "bearing on concrete actions. For each condition give an exact quote, its source, the "
        "affected person or object, and whether it is required, optional, or unresolved. "
        "Record unsupported inferences separately. A missing detail is unknown. Submit your "
        "evidence sheet before any answer is viewed. Do not consult model answers or judges.\n"
    )

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("masked_pairs", type=Path)
    parser.add_argument("new_private_directory", type=Path)
    args = parser.parse_args()
    prepare(args.masked_pairs, args.new_private_directory)
