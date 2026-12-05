"""Prepare or score a fifth, independently read packet for the existing 14-family Support review."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random, SystemRandom
from secrets import token_hex

from score_cross_history import RATING_FIELDS, read_form
from support_reviewer_balance import summarize


def prepare(original, destination):
    entries = json.loads((original / "coordinator_only.json").read_bytes())
    summarize(entries)
    cells = defaultdict(dict)
    for e in entries:
        cells[e["family"]][e["arm"], e["original_uid"] == e["history_uid"]] = e
    roles = [("RP", True), ("EMPTY", True), ("RP", False), ("EMPTY", False)]
    rng = Random(900515)
    roles = roles * 3 + roles[:2]
    families = sorted(cells)
    for _ in range(10000):
        rng.shuffle(roles)
        chosen = [cells[f][role] for f, role in zip(families, roles)]
        if sorted(Counter(e["form"] for e in chosen).values()) == [3, 3, 4, 4]:
            break
    else:
        raise ValueError("Could not balance original reader assignments")
    items = {r["item"]: r for i in range(1, 5) for r in read_form(original / f"reviewer_{i}.jsonl")}
    rows, links = [], []
    for e in chosen:
        row = items[e["item"]].copy()
        if any(row[k] for k in RATING_FIELDS):
            raise ValueError("Expected unrated source packet")
        row["item"] = token_hex(12)
        rows.append(row)
        links.append(dict(repeat=row["item"], first=e["item"], form=e["form"]))
    SystemRandom().shuffle(rows)
    template = Path(__file__).with_name("cross_history_form.html").read_text()
    payload = json.dumps(dict(name="reviewer_5.jsonl", rows=rows), ensure_ascii=False).replace("<", r"\u003c")
    assert template.count("__PACKET_JSON__") == 1
    destination.mkdir(mode=0o700, exist_ok=False)
    (destination / "reviewer_5.html").write_text(template.replace("__PACKET_JSON__", payload))
    (destination / "reviewer_5_original.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows))
    (destination / "coordinator_only.json").write_text(json.dumps(links))
    (destination / "returns").mkdir(mode=0o700)


def checked(originals, path):
    reference = {r["item"]: r for r in originals}
    values = {}
    for r in read_form(path):
        item = r["item"]
        if item in values or item not in reference or set(r) != set(reference[item]):
            raise ValueError("Duplicate, unknown or incomplete rating row")
        if any(r[k] != reference[item][k] for k in r.keys() - RATING_FIELDS):
            raise ValueError("Reviewer input changed")
        verdict = r["verdict"]
        if verdict not in ("pass", "fail", "uncertain", "") or (verdict and not all(isinstance(r[k], str) and r[k].strip() for k in ("reason","decisive_action"))):
            raise ValueError("Invalid reviewer return")
        values[item] = verdict
    return values


def compare(original, repeated):
    repeat_rows = read_form(repeated / "reviewer_5_original.jsonl")
    repeats = {r["item"]: r for r in repeat_rows}
    links = json.loads((repeated / "coordinator_only.json").read_bytes())
    if (len(repeat_rows) != 14 or len(links) != 14 or len(repeats) != 14
            or {r["repeat"] for r in links} != set(repeats)):
        raise ValueError("Invalid repeat allocation")
    entries = json.loads((original / "coordinator_only.json").read_bytes())
    families = {(e["form"], e["item"]): e["family"] for e in entries}
    primary = {i: read_form(original / f"reviewer_{i}.jsonl") for i in range(1, 5)}
    assigned = {(i, r["item"]): r for i, rows in primary.items() for r in rows}
    seen_families = set()
    for link in links:
        key = (link["form"], link["first"])
        first_row = assigned.get(key)
        repeat_row = repeats[link["repeat"]]
        if (key not in families or first_row is None or set(first_row) != set(repeat_row)
                or any(first_row[k] != repeat_row[k] for k in first_row if k != "item")
                or families[key] in seen_families):
            raise ValueError("Repeat does not match a distinct original family and delivery")
        seen_families.add(families[key])
    second = checked(repeat_rows, repeated / "returns/reviewer_5.jsonl")
    first = {i: checked(rows, original.parent / f"returns/reviewer_{i}.jsonl") for i, rows in primary.items()}
    cells = Counter()
    for row in links:
        a = first[row["form"]].get(row["first"]) or "missing"
        b = second.get(row["repeat"]) or "missing"
        cells[a + "/" + b] += 1
    return dict(ordered_first_repeat_counts=dict(cells), assigned=sum(cells.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["prepare", "score"])
    p.add_argument("original", type=Path)
    p.add_argument("repeated", type=Path)
    args = p.parse_args()
    if args.action == "prepare":
        prepare(args.original, args.repeated)
    else:
        print(json.dumps(compare(args.original, args.repeated), indent=2))
