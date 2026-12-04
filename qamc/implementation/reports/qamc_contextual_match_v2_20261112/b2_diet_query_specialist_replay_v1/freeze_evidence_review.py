"""Validate and snapshot independent evidence before opening the masked answer pairs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile


def indexed(data):
    rows = {}
    for line in data.decode().splitlines():
        row = json.loads(line)
        item = row["item"]
        if type(item) is not int or item in rows:
            raise ValueError("Expected distinct integer item numbers")
        rows[item] = row
    return rows


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def freeze(inputs, submission, pairs, destination):
    if destination.exists():
        raise FileExistsError(destination)
    source = indexed(inputs.read_bytes())
    submitted = submission.read_bytes()
    sheets = indexed(submitted)
    if not source or not sheets or not sheets.keys() <= source.keys():
        raise ValueError("Empty roster, empty submission or unrecognized item")
    for item, sheet in sheets.items():
        if set(sheet) != {"item", "deliverable", "conditions", "unsupported"}:
            raise ValueError(f"Unexpected evidence sheet fields on item {item}")
        if not nonempty(sheet["deliverable"]) or not isinstance(sheet["conditions"], list):
            raise ValueError(f"Invalid deliverable or conditions on item {item}")
        if not isinstance(sheet["unsupported"], list) or not all(map(nonempty, sheet["unsupported"])):
            raise ValueError(f"Invalid unsupported-inference list on item {item}")
        row = source[item]
        task = row["task"]
        passages = {"query": task["query"], "current_context": task["current_context"]}
        passages.update({f"fact/{i}": t for i, t in enumerate(task["facts"])})
        passages.update({f"source/{i}": t for i, t in enumerate(row["sources"])})
        for c in sheet["conditions"]:
            if (set(c) != {"from", "quote", "scope", "strength"}
                    or c["strength"] not in ("required", "optional", "unresolved")
                    or not nonempty(c["scope"]) or not nonempty(c["quote"])
                    or c["quote"] not in passages.get(c["from"], "")):
                raise ValueError(f"Invalid or untraceable condition on item {item}")

    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir(mode=0o700)
        (stage / "submitted.jsonl").write_bytes(submitted)
        manifest = dict(sha256=hashlib.sha256(submitted).hexdigest(),
                        submitted=len(sheets), missing=sorted(source.keys() - sheets.keys()))
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2))
        answers = indexed(pairs.read_bytes())
        if answers.keys() != source.keys():
            raise ValueError("Answer and evidence rosters differ")
        with (stage / "second_reader.jsonl").open("x") as out:
            for item, row in source.items():
                answer = answers[item]
                if any(row[k] != answer[k] for k in ("task", "sources")):
                    raise ValueError(f"Source packet changed on item {item}")
                if item in sheets:
                    print(json.dumps(dict(item=item, task=row["task"], sources=row["sources"],
                                          evidence=sheets[item], X=answer["X"], Y=answer["Y"]),
                                     ensure_ascii=False), file=out)
        stage.rename(destination)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("inputs", "submission", "pairs", "destination"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    print(json.dumps(freeze(**vars(args))))
