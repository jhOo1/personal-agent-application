"""Reproduce the balanced advice comparison with standard Python 3.10+."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from random import Random
import json


def require(value):
    if not value:
        raise ValueError("Panel or expected result changed")


def interval(delta):
    rng = Random(20261215)
    values = sorted(100 * sum(rng.choices(delta, k=40))/240 for _ in range(10000))
    return [round(values[i], 2) for i in (250, 9750)]


def matched(groups):
    # Select the same number of records per question. Count each allocation
    # once even if several choices have identical cost and correctness.
    dist = Counter({(0,0,0):1})
    for question in sorted(groups):
        items = [p for p in groups[question] if p["eligible"]]
        k = sum(p["order"] == "BCA" for p in items)
        options = Counter()
        for subset in combinations(items, k):
            cost = sum(p["reads"] + p["writes"] for p in subset)
            edits = sum(p["writes"] > 0 for p in subset)
            gain = sum(p["reread"]-p["original"] for p in subset)
            options[cost, edits, gain] += 1
        updated = Counter()
        for (a,b,c), x in dist.items():
            for (d,e,f), y in options.items():
                if a+d <= 107 and b+e <= 15:
                    updated[a+d,b+e,c+f] += x*y
        dist = updated
    counts = {z:v for (x,y,z),v in dist.items() if (x,y) == (107,15)}
    size = sum(counts.values())
    require(size == 150923618)
    return size, round(sum(z*n for z,n in counts.items())/size, 5)


def report(rows):
    groups = defaultdict(list)
    for p in rows:
        groups[p["question"]].append(p)
        require(not p["eligible"] or p["order"] in ("BAC","BCA"))
        require(p["eligible"] == bool(p["reads"]))
        require(not p["writes"] or p["eligible"])
        require(p["writes"] or p["reread"] == p["original"])
    require(len(groups) == 40 and all(Counter(p["reference"] for p in cell) ==
            {"ignore":2, "supportive":2, "dominant":2} for cell in groups.values()))
    eligible = [p for p in rows if p["eligible"]]
    selected = [p for p in eligible if p["order"] == "BCA"]
    omitted = [p for p in eligible if p["order"] == "BAC"]
    strict = [p for p in eligible if p["probe"] is True]
    repaired = strict + [p for p in eligible if p["repair"]]
    require(len(eligible) == 108 and len(selected) == 20)
    require(sum(p["reads"]+p["writes"] for p in selected) == 107)
    mixed = {p["question"] for p in selected} & {p["question"] for p in omitted}
    require(len(mixed) == 17)
    print("Same question and top choice, n / before / after")
    for order, part in [("BCA",selected), ("BAC",omitted)]:
        both = [p for p in part if p["question"] in mixed]
        print(order,len(both),sum(p["original"] for p in both),sum(p["reread"] for p in both))
    print("Policy, records reread, responses rewritten, gains, losses, correct")
    original = sum(p["original"] for p in rows)
    require(original == 193)
    def tally(part, arm):
        return Counter(p[arm]-p["original"] for p in part)
    for name, part, arm, expected in (
        ("Original",[], "original",193), ("All eligible",eligible,"reread",199),
        ("Omission check",strict,"reread",199), ("With quote repair",repaired,"reread",201),
        ("Selective plan",selected,"plan",196), ("Selective raw",selected,"raw",202),
        ("QAMC",selected,"reread",204)):
        changes = tally(part, arm)
        count = original + changes[1] - changes[-1]
        edits = sum(p["writes"] > 0 for p in part)
        require(count == expected)
        print(name, len(part), edits, changes[1], changes[-1], count)
    print("Reference role, original, broad, selective")
    for ref in ("ignore","supportive","dominant"):
        first = [p for p in rows if p["reference"] == ref]
        base = sum(p["original"] for p in first)
        print(ref,base,sum(p["reread"] for p in first),sum(
            p["reread"] if p["eligible"] and p["order"] == "BCA" else p["original"] for p in first))
    print("Decisive instruction on all verified uses, n / before / after")
    for cohort in (selected,omitted):
        writers = [p for p in cohort if p["writes"]]
        print(len(writers),sum(p["original"] for p in writers),sum(p["decisive"] for p in writers))
    print("Grader, gains, losses, paired change (pp), 95% interval")
    for grader in ("Qwen", "GLM", "DeepSeek"):
        change = Counter()
        gains = losses = 0
        for p in selected:
            if p["writes"]:
                before, after = p["judgments"][grader]
                change[p["question"]] += after-before
                gains += after > before
                losses += after < before
        values = [change[k] for k in sorted(groups)]
        print(grader, gains, losses, round(sum(values)*100/240,2), interval(values))
    print("Matched allocations / mean net gain", *matched(groups))


if __name__ == "__main__":
    report(json.loads(Path(__file__).with_name("profiles.json").read_bytes()))
