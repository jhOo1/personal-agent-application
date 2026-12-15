"""Exact quota comparison with dependent draws and fixed generic edits."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmation_results import require, passed, TRACKS, SEED, DRAWS
import editor_access_results as ed
from priority_check import quantile
from support_results import load

LOCK = "e0f60caa3b81b3f5fe44727c880d878d14fc47c0b247db6d2d17b9e656947df5"
DIGEST = "c856886f4b4b62f004f02f9a8ab19fd568c53e44843626b9e300bc84004e0c5f"


def partition(universe, yes, quota):
    require(yes <= universe and 0 <= quota <= len(universe), "Impossible quota")
    if quota == len(yes):
        return yes, set(), 0
    if quota < len(yes):
        return set(), yes, quota
    return yes, universe - yes, quota - len(yes)


def task_options(track, original, replacements, free):
    """Count subsets by number of edits and the resulting whole-task decision."""
    counts = Counter()
    for r in range(len(free) + 1):
        for chosen in combinations(free, r):
            scores = list(original)
            for j, value in replacements.items():
                if j not in free or j in chosen:
                    scores[j] = value
            counts[r, int(passed(track, scores))] += 1
    return counts


def expected(options, size, n, k):
    # A given configuration of r selected positions among size siblings
    # has C(n-size,k-r) possible completions in the rest of the panel.
    num = sum(count * comb(n-size, k-r) for (r, hit), count in options.items()
              if hit and 0 <= k-r <= n-size)
    return Fraction(num, comb(n, k))


def exact(cells, weights, n, k):
    """Convolve only nonconstant tasks. Inert draws still consume quota."""
    fixed = 0
    absorbed = 0
    dp = Counter({(0, 0): 1})
    for i, (size, bucket) in cells.items():
        possible = {h * weights[i] for _, h in bucket}
        if len(possible) == 1:
            fixed += possible.pop()
            continue
        absorbed += size
        out = Counter()
        for (spent, score), m in dp.items():
            for (cost, hit), cnt in bucket.items():
                if spent + cost <= k:
                    out[spent+cost, score+weights[i]*hit] += m * cnt
        dp = out
    answer = Counter()
    for (spent, score), m in dp.items():
        if 0 <= k-spent <= n-absorbed:
            answer[fixed + score] += m * comb(n-absorbed, k-spent)
    require(sum(answer.values()) == comb(n, k), "Lost allocations")
    return answer


def summarize(counts, target, scale=1):
    n = sum(counts.values())
    return dict(expectation=round(sum(h*m for h, m in counts.items()) / n / scale, 5),
                central95=[round(quantile(counts, q)/scale, 5) for q in (Fraction(1,40), Fraction(39,40))],
                at_least_private=round(sum(m for h, m in counts.items() if h >= target) / n, 7))


def panel(t, before, rows, yes, k):
    always, random, quota = partition(set(rows), yes, k)
    positions, free = defaultdict(dict), defaultdict(list)
    for key in sorted(always | random):
        i, j = map(int, key.split("-"))
        positions[i][j] = rows[key]["score"]
        if key in random:
            free[i].append(j)
    cells = {i: (len(free[i]), task_options(tr, before[i], positions[i], free[i]))
             for i, tr in t.items()}
    avg = {i: expected(o, m, len(random), quota) for i, (m, o) in cells.items()}
    return avg, cells, len(random), quota


def within(t, before, rows, yes, private):
    assigned = defaultdict(set)
    for key in rows:
        assigned[int(key.split("-")[0])].add(key)
    values = ed.wins(t, before)
    for i, keys in assigned.items():
        avg, *_ = panel({i: t[i]}, before, {k: rows[k] for k in keys}, keys & yes,
                        len(keys & private))
        values[i] = avg[i]
    return values


def rates(t, values):
    counts = [sum(values[i] for i in t if t[i] == tr) for tr in TRACKS]
    return dict(passes=[round(float(c), 5) for c in counts],
                mean=round(float((sum(counts)+counts[-1])/6), 5))


def validate(data):
    require(set(data) == {"version", "inputs", "rows"} and
            data["version"] == LOCK and data["inputs"] == DIGEST, "Wrong study")
    t, g, draft, fa, ju, active = ed.select(load("router_audit"))
    original = load("editor_access")
    ed.validate(original, fa, active, draft, t)
    rows = data["rows"]
    require(set(rows) == ju.keys()-fa.keys() and len(rows) == 283, "Wrong review pool")
    for k, row in rows.items():
        i, j = map(int, k.split("-"))
        reused = ju[k]["flags"]["private"] is True
        require(t[i] in TRACKS[:2] and set(row) == {"score", "reuse", "changed", "task"} and
                row["reuse"] is reused and type(row["changed"]) is bool and
                (row["task"] is None or type(row["task"]) is bool) and
                type(row["score"]) is int and 1 <= row["score"] <= 5 and
                (row["changed"] or row["score"] == draft[i][j]), "Invalid observation")
        if reused:
            prior = original["rows"][k]
            require(row["score"] == prior["scores"]["generic"] and
                    row["changed"] == bool(prior["groups"]["generic"]), "Replay mismatch")
    policy = {a: {k for k in rows if ju[k]["flags"][key] is True}
              for a, key in [("private", "private"), ("linked", "public")]}
    policy["task"] = {k for k in rows if rows[k]["task"] is True}
    policy["uniform"] = set(rows)
    require(len(policy["private"]) == 133 and len(policy["linked"]) == 220, "Policy changed")
    return t, g, ed.draws(original, draft, "flat", "draft"), policy


def report(data, intervals=True):
    t, g, before, masks = validate(data)
    rows = data["rows"]
    target = masks["private"]
    ref = panel(t, before, rows, target, len(target))[0]
    require(rates(t, ref)["passes"] == [200, 186, 98], "Wrong private passes")
    result = dict(seed=SEED, samples=DRAWS if intervals else 0, histories=len(set(g)),
                  no_review=rates(t, ed.wins(t, before)),
                  invalid=sum(r["task"] is None for r in rows.values()),
                  changed=sum(r["changed"] for r in rows.values()), policies={})
    for name, approved in masks.items():
        natural = panel(t, before, rows, approved, len(approved))[0]
        fixed, cells, n, k = panel(t, before, rows, approved, len(target))
        by_task = within(t, before, rows, approved, target)
        out = dict(approved=len(approved), overlap=len(approved & target), all=rates(t, natural),
                   matched=rates(t, fixed), by_task=rates(t, by_task))
        for metric, weights, scale in [("syc", {i:int(t[i]==TRACKS[1]) for i in t}, 1),
                                      ("mean", {i:1+int(t[i]==TRACKS[2]) for i in t}, 6)]:
            counts = exact(cells, weights, n, k)
            require(sum(m*h for h, m in counts.items()) ==
                    sum(counts.values())*sum(weights[i]*fixed[i] for i in t), "Different expectations")
            out[metric] = summarize(counts, sum(weights[i]*ref[i] for i in t), scale)
        if intervals and name != "private":
            groups = {tr:defaultdict(list) for tr in TRACKS}
            for i, tr in t.items():
                groups[tr][g[i]].append(float(ref[i]-fixed[i]))
            out["private_minus_matched_pp_ci"] = ed.joint_bootstrap(groups, DRAWS)
        result["policies"][name] = out
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = report(load("review_budget"))
    if args.save:
        args.save.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    if args.check:
        require(result == json.loads(args.check.read_bytes()), "Changed budget comparison")
    for name, r in result["policies"].items():
        print(name, r["approved"], r["all"], r["matched"], r["by_task"], r["syc"],
              r.get("private_minus_matched_pp_ci", {}).get(TRACKS[1]))
