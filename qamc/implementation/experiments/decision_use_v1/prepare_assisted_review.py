"""Make one self-contained, editable review copy from an AI draft and its blank form.

The original shuffled forms, annotations and generated files stay in the private
directory. No evaluation key or previous human responses are used.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

ASSIGNMENTS = {"jh": "A", "lyp": "B"}
MODEL = "gpt-6.3-astra"


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate field or item identifier")
    return obj


def inputs(folder, reviewer):
    letter = ASSIGNMENTS[reviewer]
    html = (folder / f"review-{letter}.html").read_text(encoding="utf8")
    text = html.split("const cases=", 1)[1].split(",name='qamc-human-", 1)[0]
    items = json.loads(text, object_pairs_hook=unique)
    draft = json.loads((folder / f"ai-{reviewer}.json").read_bytes(), object_pairs_hook=unique)
    if (draft.get("name"), draft.get("reviewer"), draft.get("source")) != (
            "qamc-ai-draft-" + reviewer, reviewer, MODEL):
        raise ValueError("Draft assignment or model mismatch")
    votes = draft["votes"]
    if len(items) != 332 or len(votes) != len(items) or set(votes) != {x["id"] for x in items}:
        raise ValueError("Expected all 332 distinct letter IDs")
    result = []
    for i, x in enumerate(items, 1):
        v = votes[x["id"]]
        labels, note = v["labels"], v["note"]
        if (len(x["preferences"]) != 5 or not isinstance(note, str)
                or not isinstance(labels, list) or len(labels) != 6
                or labels[0] not in ("", "1", "2", "3", "4", "5")
                or any(a not in ("", "Follows", "Does not follow") for a in labels[1:])
                or ("" in labels and not note.strip())):
            raise ValueError(f"Invalid labels or missing uncertainty note for letter {i}")
        # Whitelist fields so that the deliverable cannot contain grader metadata.
        result.append(dict(id=x["id"], task=x["task"], response=x["response"],
                           preferences=x["preferences"], labels=labels, note=note))
    return result


def build(folder, reviewer):
    items = inputs(folder, reviewer)
    payload = json.dumps(dict(reviewer=reviewer, form=ASSIGNMENTS[reviewer],
                              model=MODEL, items=items), ensure_ascii=False, separators=(",", ":"))
    digest = sha256(payload.encode()).hexdigest()[:16]
    template = Path(__file__).with_name("assisted_review.html").read_text(encoding="utf8")
    page = template.replace("__DIGEST__", digest).replace("__REVIEWER__", reviewer)
    page = page.replace("__PAYLOAD__", payload.replace("<", r"\u003c"))
    out = folder / f"review-{reviewer}.html"
    if out.exists() and out.read_text(encoding="utf8") != page:
        raise FileExistsError(f"Refusing to replace a different copy: {out.name}")
    if not out.exists():
        out.write_text(page, encoding="utf8", newline="\n")
    print(out.name, len(items), "letters,", sum(x["labels"].count("") for x in items),
          "unresolved fields,", sum(bool(x["note"]) for x in items), "notes")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("reviewer", choices=ASSIGNMENTS)
    args = parser.parse_args()
    build(args.folder, args.reviewer)
