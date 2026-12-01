"""Freeze a small balanced comparison on the pinned NLSI validation split."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path

from compile_contract import action_schema


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
OUT = RUN / "private"
VALIDATION_SHA = "8e1740ee18740a50304da07129e3beafad45b71d469d6bdec47784b718ffc932"
WITNESSES = ("val_0141", "val_0249", "val_0213", "val_0238", "val_0028", "val_0243")
TYPES = ("chains_domains", "chains_simple", "multiple_instructions", "no_instructions", "override", "simple")


def fingerprint(value):
    return sha256(value).hexdigest()


def once(path, value):
    encoded = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if path.exists():
        if path.read_text() != encoded:
            raise ValueError(f"Frozen file changed: {path.name}")
    else:
        with path.open("x") as file:
            file.write(encoded)


def sample(rows):
    by_id = {r["example_id"]: r for r in rows}
    chosen = [by_id[key] for key in WITNESSES]
    groups = {r["metadata"]["dialogue_id"] for r in chosen}
    order = sorted(rows, key=lambda r: fingerprint(("nlsi-execution-qualification-v1:" + r["example_id"]).encode()))
    for label in TYPES:
        count = sum(r["metadata"]["example_type"] == label for r in chosen)
        for entry in order:
            group = entry["metadata"]["dialogue_id"]
            if count == 4:
                break
            if entry["metadata"]["example_type"] == label and group not in groups:
                chosen.append(entry)
                groups.add(group)
                count += 1
        if count != 4:
            raise ValueError("Unable to find four different validation dialogues in one category")
    if len(chosen) != len(groups) or len(chosen) != 24:
        raise ValueError("Expected 24 distinct dialogue groups")
    return chosen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validation", type=Path)
    parser.add_argument("prompt", type=Path, help="Author DIRECT.txt at the pinned commit")
    args = parser.parse_args()
    os.umask(0o077)
    data, prompt = args.validation.read_bytes(), args.prompt.read_bytes()
    if fingerprint(data) != VALIDATION_SHA:
        raise ValueError("Only the author validation source is eligible")
    rows = sample([json.loads(line) for line in data.splitlines()])
    schema = action_schema(prompt.decode())
    model = []
    references = []
    for entry in rows:
        opaque = fingerprint(("nlsi-execution-case:" + entry["example_id"]).encode())[:20]
        model.append({"key": opaque, "dialogue": entry["user_utterance"], "history": [
            {"id": f"M{i}", "text": entry["text"]} for i, entry in enumerate(
                {"text": r["nl_instruction"]} for r in entry["all_standing_instructions"])]})
        references.append({"key": opaque, "id": entry["example_id"], **entry["metadata"],
                           "reference_calls": entry["api_calls"],
                           "reference_standing_instructions": entry["applicable_standing_instructions"]})
    OUT.mkdir(mode=0o700, parents=True, exist_ok=True)
    once(OUT / "SOURCE.json", {"schema": {k: sorted(v) for k, v in schema.items()},
                              "author_prompt": prompt.decode(), "rows": model,
                              "validation_sha256": VALIDATION_SHA,
                              "prompt_sha256": fingerprint(prompt)})
    once(OUT / "REFERENCES.json", references)
    print(json.dumps({"items": len(model), "unique_dialogues": len({r["dialogue_id"] for r in references}),
                      "strata": Counter(r["example_type"] for r in references),
                      "witnesses": len(WITNESSES), "new_model_calls": 0}, sort_keys=True))


if __name__ == "__main__":
    main()
