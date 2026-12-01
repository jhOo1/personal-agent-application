"""Summarize frozen, masked readings for the 32 visible supporting preferences."""
import argparse
from collections import Counter
import json
from pathlib import Path


ARMS = ("ORIGINAL", "REPEAT", "COMPACT", "SCOPE", "COMBINED")
FILES = ("review_01_09.json", "review_10_18.json", "review_19_27.json")
GRADES = ("concrete", "compatible", "absent", "unresolved")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(directory):
    key = read(directory / "arm_key.private.json")
    seen = set()
    for filename in FILES:
        for case, supports in read(directory / filename).items():
            item = key[case]
            if case in seen or set(supports) != set(item["sources"]):
                raise ValueError(f"Duplicate case or mismatched preference list in {case}")
            seen.add(case)
            labels = item["labels"]
            if set(labels.values()) != set(ARMS) or set(labels) != set("ABCDE"):
                raise ValueError(f"Invalid masking key in {case}")
            for source, readings in supports.items():
                if set(readings) != set(labels):
                    raise ValueError(f"Missing draft in {case}, {source}")
                if any(value["grade"] not in GRADES or type(value["over"]) is not bool
                       or not value["reason"].strip() for value in readings.values()):
                    raise ValueError(f"Invalid reading in {case}, {source}")
                yield case, source, item["group"], {labels[k]: v for k, v in readings.items()}
    if seen != set(key):
        raise ValueError("Missing reviews for registered cases")


def useful(reading):
    return reading["grade"] == "concrete" and not reading["over"]


def missing_or_disqualifying(reading):
    return reading["grade"] == "absent" or reading["over"]


def count(rows):
    return {"sources": len(rows), "tasks": len({case for case, *_ in rows}),
            "groups": len({group for _, _, group, _ in rows})}


def summary(rows):
    coverage = count(rows)
    if coverage != {"sources": 32, "tasks": 27, "groups": 17}:
        raise ValueError(f"Unexpected registered coverage {coverage}")
    by_arm = {}
    for arm in ARMS:
        grades = Counter(r[3][arm]["grade"] for r in rows)
        by_arm[arm] = {g: grades[g] for g in GRADES}
        by_arm[arm]["over"] = sum(r[3][arm]["over"] for r in rows)
    contrasts = {}
    for controls in (("ORIGINAL",), ("REPEAT",), ("ORIGINAL", "REPEAT")):
        name = "_AND_".join(controls)
        common = [x for x in rows if all(useful(x[3][arm]) for arm in controls)]
        recoverable = [x for x in rows if all(not useful(x[3][arm]) for arm in controls)]
        contrasts[name] = {
            "useful_in_controls": count(common),
            "useful_to_missing_or_disqualifying": count([x for x in common if missing_or_disqualifying(x[3]["COMPACT"])]),
            "useful_to_compatible_only": count([x for x in common if x[3]["COMPACT"]["grade"] == "compatible" and not x[3]["COMPACT"]["over"]]),
            "nonconcrete_or_over_to_useful": count([x for x in recoverable if useful(x[3]["COMPACT"])]),
            "missing_or_disqualifying_to_useful": count([x for x in recoverable if useful(x[3]["COMPACT"]) and all(missing_or_disqualifying(x[3][arm]) for arm in controls)]),
        }
    concerns = contrasts["ORIGINAL_AND_REPEAT"]["useful_to_missing_or_disqualifying"]["groups"]
    return {"coverage": coverage, "source_draft_readings": len(rows) * len(ARMS),
            "arm_readings": by_arm, "compact_against": contrasts,
            "two_group_protection_flag": concerns >= 2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("masked_reading_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(summary(list(records(args.masked_reading_directory))), indent=2))


if __name__ == "__main__":
    main()
