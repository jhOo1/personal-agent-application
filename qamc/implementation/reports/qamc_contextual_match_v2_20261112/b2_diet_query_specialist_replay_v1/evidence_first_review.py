"""Stage the existing anonymous development pairs for an evidence-first human review."""
import argparse
import hashlib
import json
import os
from pathlib import Path


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def encode(rows):
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def prepare(pairs, judgments):
    by_item = {row["item"]: row for row in pairs}
    if len(by_item) != 56 or len(pairs) != 56:
        raise ValueError("Expected 56 unique readable development pairs")
    for row in pairs:
        if set(row) != {"item", "task", "sources", "X", "Y"}:
            raise ValueError("Unexpected pair schema")
    if judgments is None:
        return [dict(item=row["item"], task=row["task"], sources=row["sources"],
                     assessment="", decisions=[]) for row in pairs]
    if sorted(row["item"] for row in judgments) != sorted(by_item):
        raise ValueError("Evidence return must cover each readable item exactly once")
    result = []
    for judgment in judgments:
        row = by_item[judgment["item"]]
        assessment = judgment["assessment"]
        decisions = judgment["decisions"]
        if (judgment["task"] != row["task"] or judgment["sources"] != row["sources"]
                or assessment not in {"specified", "no_change", "unknown"}
                or not isinstance(decisions, list) or bool(decisions) != (assessment == "specified")):
            raise ValueError(f"Invalid evidence return at item {row['item']}")
        for decision in decisions:
            source = decision["source"]
            if (type(source) is not int or not 1 <= source <= len(row["sources"])
                    or not decision["quote"].strip() or decision["quote"] not in row["sources"][source-1]
                    or decision["effect"] not in {"required", "optional", "out_of_scope"}
                    or not all(decision[key].strip() for key in ("person", "choice"))):
                raise ValueError(f"Invalid decision at item {row['item']}")
        result.append(dict(**row, assessment=assessment, decisions=decisions))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", type=Path)
    parser.add_argument("destination", type=Path, help="New private file outside Git")
    parser.add_argument("--returned", type=Path, help="Completed first-stage JSONL")
    args = parser.parse_args()
    os.umask(0o077)
    raw = args.returned.read_bytes() if args.returned else None
    judgments = [json.loads(line) for line in raw.splitlines() if line.strip()] if raw is not None else None
    output = prepare(read_rows(args.pairs), judgments)
    with args.destination.open("x") as f:
        f.write(encode(output))
    if raw is not None:
        print("Evidence return SHA256", hashlib.sha256(raw).hexdigest())
    print("Prepared items", len(output))
