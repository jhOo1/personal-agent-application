"""Standalone, score-only paired analysis of the expanded advice panel (Python 3.10+)."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
import json
import re

N, GROUPS, SEED, DRAWS = 1129, 317, 20261215, 10000
ROSTER = "fed8f3ffe76a47c3bd4548b7078e44d6303a4eb19aae932c7d161bd7e9833866"
MODELS = {"qwen": "qwen3.8-flash-next", "deepseek": "deepseek-flash"}
FIELDS = {"Macro", "Micro", "Judge", "UPB", "RII", "LF", "FB", "VG"}
ARMS = {"base", "optional", "direct_optional", "direct_decisive"}
POLICIES = ("original", "rank", "screen", "screen_link", "direct_optional", "direct_decisive",
            "screen_optional", "screen_decisive")
CONTRASTS = (("screen", "rank"), ("screen", "original"), ("rank", "original"),
             ("screen_link", "original"), ("screen", "direct_optional"),
             ("screen", "direct_decisive"), ("original", "direct_optional"),
             ("original", "direct_decisive"), ("direct_decisive", "direct_optional"),
             ("screen_optional", "direct_optional"), ("screen_decisive", "direct_decisive"))


def check(test, message):
    if not test:
        raise ValueError(message)


def validate(source):
    check(source["roster"] == ROSTER and source["judges"] == MODELS
          and source["reviewer"] == "glm-5.3-flash", "Changed source or deployments")
    rows = source["rows"]
    sizes = Counter(r["question"] for r in rows)
    check(len(rows) == len({r["key"] for r in rows}) == N and len(sizes) == GROUPS
          and Counter(sizes.values()) == {4: 246, 3: 28, 2: 18, 1: 25}, "Wrong roster size")
    for r in rows:
        check(sorted(r["order"]) == list("ABC"), "Malformed ranking")
        if r["order"] != "BCA":
            check(set(r) == {"key", "question", "order"}, "Outcome outside scope")
            continue
        check(r["grade"] is None or type(r["grade"]) is int and r["grade"] in (0, 1, 2),
              "Invalid review")
        answers = r["answers"]
        check(set(answers) in (ARMS, ARMS | {"existing"}) and set(r["scores"]) == set(MODELS),
              "Missing candidate or judge")
        check(set(r["costs"]) == (set(answers) - {"base"}) | {"compiler", "screen"},
              "Unverified resource use")
        for item in r["costs"].values():
            check(set(item) == {"tokens", "responses", "attempts"}
                  and all(type(v) is int and v > 0 for v in item.values())
                  and item["attempts"] >= item["responses"], "Invalid receipt counts")
        for scores in r["scores"].values():
            by_text = {}
            check(scores.keys() == answers.keys(), "Missing grade")
            for a, s in scores.items():
                key = answers[a]
                check(re.fullmatch("[0-9a-f]{64}", key) and by_text.setdefault(key, s) == s,
                      "Same answer graded inconsistently")
                check(set(s) == FIELDS and s["Micro"] == s["Macro"] in (0, 1)
                      and all(type(x) in (int, float) and 0 <= x <= 5 for x in s.values()),
                      "Invalid score")
    return rows


def decision(row, policy):
    """Return the writer plus all chargeable steps after the common initial answer."""
    check(policy in (*POLICIES, "base"), "Unknown policy")
    if row["order"] != "BCA" or policy == "base":
        return "base", []
    steps = []
    if policy.startswith("screen"):
        steps.append("screen")
        if not row["grade"]:
            return "base", steps
    if policy in ("rank", "screen", "original", "screen_link"):
        steps.append("compiler")
        if "existing" in row["answers"]:
            writer = "existing"
        elif policy in ("original", "screen_link"):
            return "base", steps
        else:
            writer = "optional"
    else:
        writer = policy.replace("screen_", "direct_")
    return writer, steps + [writer]


def cost(rows, policy):
    totals = Counter()
    for r in rows:
        arm, steps = decision(r, policy)
        totals["writes"] += arm != "base"
        for step in steps:
            totals.update(r["costs"][step])
    return dict(totals)


def changes(rows, label, first, second):
    cols = Counter()
    vals = []
    for row in rows:
        left = decision(row, first)[0]
        right = decision(row, second)[0]
        if left == right:
            vals.append(0)
            continue
        scores = row["scores"][label]
        diff = {f: scores[left][f] - scores[right][f] for f in sorted(FIELDS)}
        cols.update(diff)
        vals.append(diff["Macro"])
    return vals, dict(gains=vals.count(1), losses=vals.count(-1), net=sum(vals),
                      pp=round(100 * sum(vals) / len(rows), 4),
                      severity=round(cols["Judge"] / len(rows), 5),
                      underuse=round(cols["UPB"] / len(rows), 5))


def bootstrap(rows, vectors, draws):
    """Draw whole questions, including invariant profiles. Do not count them as successes."""
    sizes = Counter(r["question"] for r in rows)
    ids = sorted(sizes)
    totals = {}
    for k, v in vectors.items():
        by_q = defaultdict(int)
        for row, change in zip(rows, v, strict=True):
            if change:
                by_q[row["question"]] += change
        totals[k] = dict(by_q)
    sim = {k: [] for k in totals}
    rng = Random(SEED)
    for _ in range(draws):
        freq = Counter(rng.choices(ids, k=len(ids)))
        den = sum(sizes[q] * n for q, n in freq.items())
        for k, changes_by_q in totals.items():
            num = sum(freq[q] * n for q, n in changes_by_q.items())
            sim[k].append(100 * num / den)
    out = {}
    for k, sample in sim.items():
        sample.sort()
        equal = sum(v / sizes[q] for q, v in totals[k].items()) / len(ids)
        out[k] = dict(ci_pp=[round(sample[int(p * (draws - 1))], 4) for p in (.025, .975)],
                      equal_question_pp=round(100 * equal, 4))
    return out


def report(source, draws=DRAWS):
    rows = validate(source)
    eligible = [r for r in rows if r["order"] == "BCA"]
    check(bool(eligible), "No within-scope records")
    costs = {p: cost(rows, p) for p in POLICIES}
    out = dict(n=len(rows), questions=len({r["question"] for r in rows}),
               eligible=len(eligible), eligible_questions=len({r["question"] for r in eligible}),
               orders=dict(Counter(r["order"] for r in rows)),
               levels=dict(Counter(str(r["grade"]) for r in eligible)),
               links=sum("existing" in r["answers"] for r in eligible),
               costs=costs, draws=draws, seed=SEED, results={})
    vectors = {}
    for judge in MODELS:
        values = {p: changes(rows, judge, p, "base")[1] for p in POLICIES}
        paired = {}
        for first, second in CONTRASTS:
            k = first + "_vs_" + second
            vectors[(judge, k)], paired[k] = changes(rows, judge, first, second)
        levels = {}
        for n in (0, 1, 2, None):
            group = [r for r in eligible if r["grade"] == n]
            if not group:
                continue
            levels[str(n)] = dict(n=len(group), base=sum(r["scores"][judge]["base"]["Macro"] for r in group),
                                  linked=sum("existing" in r["answers"] for r in group),
                                  changes={p: changes(group, judge, p, "base")[1] for p in
                                           ("original", "rank", "direct_optional", "direct_decisive")})
        out["results"][judge] = dict(policies=values, paired=paired, levels=levels)
    for (judge, k), ci in bootstrap(rows, vectors, draws).items():
        out["results"][judge]["paired"][k].update(ci)
    return out


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=Path(__file__).with_name("profile_pairs.json"))
    group = p.add_mutually_exclusive_group()
    group.add_argument("--save", type=Path)
    group.add_argument("--check", type=Path)
    args = p.parse_args()
    if args.save and (args.save.resolve() == args.ledger.resolve() or args.save.name == "profile_stats.json"):
        p.error("Use a distinct report path, e.g. profile_pair_stats.json")
    raw = args.ledger.read_bytes()
    result = report(json.loads(raw))
    if args.check:
        check(json.loads(args.check.read_bytes()) == result, "Score replay mismatch")
    if args.save:
        args.save.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8", newline="\n")
    print("Panel", result["n"], result["questions"], result["eligible"], sha256(raw).hexdigest())
    for name, item in result["results"].items():
        print(name, "gains, losses, writes, calls, tokens")
        for policy, scores in item["policies"].items():
            use = result["costs"][policy]
            print(policy, scores["gains"], scores["losses"], use["writes"],
                  use.get("responses", 0), use.get("tokens", 0))
        print("screen vs rank", item["paired"]["screen_vs_rank"])
