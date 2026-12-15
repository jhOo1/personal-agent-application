"""Condition profile allocation on the actual number of model requests and rewrites."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require
from intent_results import prepare, LOCK, policy
from priority_check import quantile
from support_results import load
from within_question import change


def recover(root, out, assets):
    import intent_run as t
    from paired_jobs import local_client, b
    from exception_cost import CountCalls

    os.environ["TIKTOKEN_CACHE_DIR"] = str(root.resolve() / "token-cache")
    original = local_client(out)
    cases, _ = t.sampler.sample(assets / "rp.zip")
    require(t.LOCK == LOCK and t.sampler.rank(cases) == t.DIGEST, "Study changed")
    rows = prepare(load("intent"), load("intent_meta"))
    ledger = {}
    for row in rows:
        key = row["label"]
        ref = json.loads((out / t.NAME / (key + ".json")).read_bytes())
        _, _, q, record = cases[key]
        task, records = t.assignment(q, record)
        counter = CountCalls(original, b.fill.sha)
        c = t.Trial(counter, key)
        base, meta = t.previous.prior.advice.control(c, key, task, records)
        require(ref["answers"]["v41"] == b.fill.sha(base) and row["action"] == meta["action"],
                "Different base answer")
        base_calls = len(counter.requests)

        def read():
            return t.previous.prior.support.compile_policy(c, key, task, records)[1]

        evidence = policy.replacement(row["action"], row["order"], records, read, mode="first")
        reads = len(counter.requests) - base_calls
        answer = base
        if evidence is not None:
            spec = t.wire(*t.previous.prior.support.action.writer(evidence, "use"), 8192)
            answer = t.retry_writer(c, "rewrite", "Write-exclusion", spec)
        require(ref["answers"]["first"] == b.fill.sha(answer) and
                ref["scores"] == {a: row["scores"][a] for a in t.ARMS},
                "Wrong evidence or answer")
        ledger[key] = [base_calls, reads, len(counter.requests) - base_calls - reads]
    return dict(version=LOCK, calls=ledger)


def choices(cell):
    quota = sum(r["order"] == "BCA" for r in cell)
    return Counter(total(picked) for picked in combinations(cell, quota))


def total(part):
    part = list(part)
    return (sum(r["read"] + r["write"] for r in part),
            sum(int(r["write"] > 0) for r in part), sum(change(r) for r in part))


def allocate(groups):
    # Each subset within a question is equally likely. Combine multiplicities exactly.
    dist = Counter({(0, 0, 0): 1})
    for q in sorted(groups):
        updated = Counter()
        for (cost, writes, net), n in choices(groups[q]).items():
            for (prev, w, x), count in dist.items():
                updated[cost + prev, writes + w, net + x] += n * count
        dist = updated
    return dist


def describe(values):
    n = sum(values.values())
    require(n > 0, "Empty allocation group")
    return dict(allocations=n, expected=round(sum(v * count for v, count in values.items()) / n, 5),
                central_95=[quantile(values, q) for q in (Fraction(1, 40), Fraction(39, 40))],
                support=[min(values), max(values)])


def report(data):
    rows = prepare(load("intent"), load("intent_meta"))
    require(data["version"] == LOCK and set(data["calls"]) == {r["label"] for r in rows},
            "Different panel")
    groups = defaultdict(list)
    for row in rows:
        base, read, write = data["calls"][row["label"]]
        require(all(type(x) is int and x >= 0 for x in (base, read, write)) and base > 0
                and bool(read) == policy.should_read(row["action"], row["order"], 1, "first")
                and bool(write) == bool(row["groups"]["first"]), "Unexpected call counts")
        row.update(base=base, read=read, write=write)
        if read:
            groups[row["question"]].append(row)
    selected = [r for r in rows if r["read"] and r["order"] == "BCA"]
    calls, n, net = total(selected)
    require((len(selected), n, net) == (20, 15, 11), "Incorrect ranking outcome")
    levels = {name: Counter() for name in ("quota", "same_calls", "same_calls_and_writes")}
    for (budget, writes, effect), count in allocate(groups).items():
        levels["quota"][effect] += count
        if budget == calls:
            levels["same_calls"][effect] += count
            if writes == n:
                levels["same_calls_and_writes"][effect] += count
    summary = {k: describe(v) for k, v in levels.items()}
    expected = load("within_question")["read"]
    require(summary["quota"]["allocations"] == expected["allocations"] and
            abs(summary["quota"]["expected"] - expected["expected"]) < 0.0001, "Allocation drift")
    counts = {}
    for name, group in (("first", [r for r in rows if r["read"]]), ("strict", selected)):
        counts[name] = dict(profiles=len(group), rewrites=total(group)[1],
                            reader_calls=sum(r["read"] for r in group),
                            writer_calls=sum(r["write"] for r in group),
                            net=total(group)[-1])
    return dict(controls=sum(r["base"] for r in rows), increments=counts, distributions=summary)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--recover", type=Path, nargs=3, metavar=("ROOT", "OUT", "ASSETS"))
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    if args.recover:
        ledger = recover(*args.recover)
        if args.ledger.exists():
            require(ledger == json.loads(args.ledger.read_bytes()), "Changed calls")
        else:
            args.ledger.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    result = report(json.loads(args.ledger.read_bytes()))
    if args.check:
        require(result == json.loads(args.check.read_bytes()), "Budget check changed")
    if args.save:
        args.save.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result)
