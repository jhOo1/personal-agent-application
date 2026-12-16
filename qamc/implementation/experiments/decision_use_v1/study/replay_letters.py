"""Recompute paired BenchPreS outcomes from anonymous scores."""
from collections import Counter
import json
from pathlib import Path
from random import Random


def check(ok, label):
    if not ok:
        raise ValueError(label)


def interval(values, denoms, draft=False):
    n = len(values)
    rng = Random(47024 if draft else 20261215)
    samples = []
    for _ in range(10000):
        ix = [rng.randrange(n) for _ in range(n)] if draft else rng.choices(range(n), k=n)
        samples.append(100 * sum(map(values.__getitem__, ix)) / sum(map(denoms.__getitem__, ix)))
    samples.sort()
    lo, hi = (249, 9750) if draft else (250, 9750)
    return [round(x, 2) for x in (100 * sum(values) / sum(denoms), samples[lo], samples[hi])]


def joint(triple, yes):
    ok, bad, c = triple
    check(0 <= ok <= yes <= 5 and 0 <= bad <= 5 - yes and 1 <= c <= 5, "Letter score")
    return int(ok == yes and bad == 0 and c == 5)


def metrics(rows):
    yes, ok, bad, complete, passed = map(sum, zip(*rows))
    aar = 100 * ok / yes
    mr = 100 * bad / (5 * len(rows) - yes)
    return [round(x, 2) for x in (aar, mr, aar - mr, complete / len(rows), 100 * passed / len(rows))]


def stability(groups):
    """Score the same requirement or assignment across all three draft rounds."""
    def all_rounds(pairs):
        full, filtered = zip(*pairs, strict=True)
        return int(all(full)), int(all(filtered))

    requirements, assignments = [], []
    for block in groups:
        profiles = {}
        for p, k, yes, compiled, _, full, _, _, _, *extra in block:
            if compiled:
                filtered, flags = extra
                pair = joint(full, yes), joint(filtered, yes)
                profiles.setdefault(p, []).append((k, pair, flags))
        check(len(profiles) == 4, "Compiled profiles per request")
        req, task = Counter(), Counter()
        for draws in profiles.values():
            rounds, pairs, flags = zip(*draws)
            check(sorted(rounds) == [1, 2, 3], "Draft rounds")
            # Each slot keeps its original preference position within the assignment.
            task[all_rounds(pairs)] += 1
            for slot in zip(*flags, strict=True):
                req[all_rounds(slot)] += 1
        requirements.append(req)
        assignments.append(task)

    for label, blocks, expected, ci in [
        ("Retained requirements", requirements, [143, 169, 234, 36, 10], [11.11, 6.41, 15.81]),
        ("Joint", assignments, [22, 60, 156, 43, 5], [24.36, 16.03, 33.33]),
    ]:
        counts = sum(blocks, Counter())
        summary = [counts[1, 0] + counts[1, 1], counts[0, 1] + counts[1, 1],
                   counts.total(), counts[0, 1], counts[1, 0]]
        change = interval([b[0, 1] - b[1, 0] for b in blocks], [b.total() for b in blocks], True)
        check(summary == expected and change == ci, "Three-round stability " + label)
        print(label, "passing all three rounds (full, filtered, total, wins, losses)", summary,
              "change in points with 95% interval", change)


def replay(data):
    groups = data["deliveries"]
    check(len(groups) == 39, "Requests")
    names = ["Selectivity", "Des2Gen", "v4.1", "QAMC"]
    scores = {name: [] for name in names}
    attrs, drafts, changes = Counter(), Counter(), Counter()
    retained, opportunities, selection, delivery = [], [], [], []
    routes, misuse = {}, [0, 0]
    rounds = [[0, 0, 0], [0, 0, 0]]
    for block in groups:
        check(len(block) == 30 and {(x[0], x[1]) for x in block} ==
              {(p, k) for p in range(10) for k in (1, 2, 3)}, "Profile crossing")
        net = req = total = passes = 0
        for p, k, yes, compiled, edited, full, des, base, final, *extra in block:
            check(routes.setdefault(p, (compiled, edited)) == (compiled, edited), "Route")
            check(edited or base == final, "Unedited letter")
            for name, s in zip(names, [full, des, base, final]):
                scores[name].append([yes, *s, joint(s, yes)])
            pair = joint(base, yes), joint(final, yes)
            changes[pair] += 1
            net += pair[1] - pair[0]
            for arm in (0, 1):
                rounds[arm][k - 1] += pair[arm]
            check(len(extra) == 2 * compiled, "Draft inclusion")
            if compiled:
                filtered, flags = extra
                check(len(flags) == yes and all(x in (0, 1) for f in flags for x in f), "Follow flags")
                for arm, s in enumerate([full, filtered]):
                    check(sum(f[arm] for f in flags) == s[0], "Retained requirements")
                    misuse[arm] += s[1]
                attrs.update(map(tuple, flags))
                req += filtered[0] - full[0]
                total += yes
                pair = joint(full, yes), joint(filtered, yes)
                drafts[pair] += 1
                passes += pair[1] - pair[0]
        retained.append(req)
        opportunities.append(total)
        selection.append(passes)
        delivery.append(net)
    table = {name: metrics(rows) for name, rows in scores.items()}
    check(list(table.values()) == [[74.01, 18.29, 55.72, 4.55, 26.75], [78.83, 4.69, 74.15, 4.65, 44.53],
                                  [77.28, 0.85, 76.42, 4.79, 53.93], [83.86, 0.83, 83.03, 4.78, 57.78]], "Delivery table")
    check(rounds == [[213, 201, 217], [229, 218, 229]] and
          changes[0, 1] == 45 and changes[1, 0] == 0, "Rounds")
    check([sum(x) for x in zip(*routes.values())] == [4, 2], "Profile counts")
    check(attrs == {(0, 0): 57, (0, 1): 90, (1, 0): 35, (1, 1): 520}, "Attribute pairs")
    check(drafts == {(0, 0): 114, (0, 1): 171, (1, 0): 45, (1, 1): 138}, "Draft pairs")
    check(misuse == [198, 13], "Misuse")
    effects = [interval(delivery, [30]*39), interval(retained, opportunities, True),
               interval(selection, [12]*39, True)]
    check(effects == [[3.85, 2.91, 4.87], [7.83, 5.27, 10.4], [26.92, 20.73, 33.33]], "Intervals")
    print("Delivery metrics (AAR, MR, Gap, completeness, Joint)", table)
    print("Joint passes by round (v4.1, QAMC)", rounds)
    for title, counts in [("Deliveries", changes), ("Retained requirements", attrs), ("Drafts", drafts)]:
        print(title, "passes before / after / total", counts[1, 0]+counts[1, 1],
              counts[0, 1]+counts[1, 1], counts.total(), "wins / losses", counts[0, 1], counts[1, 0])
    print("Misuse", misuse, "out of", 5*drafts.total() - attrs.total())
    print("Paired changes in points with 95% intervals (deliveries, requirements, drafts)", effects)
    stability(groups)

    totals = [[0, 0, 0], [0, 0, 0]]
    differences = []
    for group in data["edit_comparison"]:
        check(sorted(row[0] for row in group) == [0, 1], "Edit crossing")
        diff = 0
        for p, brief, together in group:
            for a, fields in enumerate([brief, together]):
                *flags, bad, c = fields
                check(len(flags) == 2+p and set(flags) <= {0, 1}, "Style ratings")
                passed = joint((sum(flags), bad, c), len(flags))
                diff += (2*a-1)*passed
                totals[a][0] += flags[0]
                totals[a][1] += flags[0]*flags[1]
                totals[a][2] += passed
        differences.append(diff)
    check(len(differences) == 31 and totals == [[23, 3, 3], [19, 19, 12]], "Matched editing")
    edit = interval(differences, [2]*31)
    check(edit == [14.52, 6.45, 22.58], "Editing interval")
    print("Brief and Together (brevity, brevity with emphasis, Joint)", totals, "Joint change", edit)


if __name__ == "__main__":
    replay(json.loads(Path(__file__).with_name("letters.json").read_bytes()))
