"""Count generation requests by replaying the locked candidate and controls offline."""
from argparse import ArgumentParser
from pathlib import Path
import os
import json

from confirmation_results import require
from exception_results import ARMS, LOCK, validate


class CountCalls:
    """Count distinct wire/slot pairs, including structural retries but no network retries."""

    def __init__(self, client, sha):
        self.client = client
        self.sha = sha
        self.requests = set()

    def ask(self, slot, stage, request):
        self.requests.add(self.sha([slot, request]))
        return self.client.ask(slot, stage, request)


def replay(root, out, assets):
    import exception_run as run
    from paired_jobs import b, local_client, wire

    os.environ["TIKTOKEN_CACHE_DIR"] = str(root.resolve() / "token-cache")
    require(run.LOCK == LOCK, "Policy changed")
    costs = {}
    client = local_client(out)
    for label, case in run.cases(assets).items():
        path = out / run.NAME / (label + ".json")
        if not path.exists():
            raise FileNotFoundError("Incomplete trial")
        row = json.loads(path.read_bytes())
        require(row["input"] == b.fill.sha([LOCK, label, case]), "Different trial")
        _, _, task, history, _ = case
        counter = CountCalls(client, b.fill.sha)
        c = run.Fresh(counter)
        answer, meta = run.prior.advice.control(c, label, task, history)
        require(row["answers"]["v41"] == b.fill.sha(answer) and row["action"] == meta["action"],
                "Changed answer or route")
        base = len(counter.requests)
        views = {}
        if run.policy.denied(meta["action"]):
            _, packet, _ = run.prior.support.compile_policy(c, label, task, history)
            views = run.policy.alternatives(meta["action"], packet, history)
        read = len(counter.requests) - base
        keys = counter.requests.copy()
        extra = {}
        for name in ARMS[1:]:
            counter.requests = keys.copy()
            text = answer
            if views.get(name) is not None:
                req = wire(*run.prior.support.action.writer(views[name], "use"), 8192)
                text = run.retry_writer(c, label + "/write", "Write-exclusion", req)
            require(b.fill.sha(text) == row["answers"][name], "Replayed different delivery")
            extra[name] = len(counter.requests - keys)
        costs[label] = dict(base=base, read=read, extra=extra)
    return dict(version=LOCK, counts=costs)


def report(ledger, costs):
    rows = validate(ledger)
    require(costs["version"] == LOCK, "Different policy")
    counts = costs["counts"]
    require(set(counts) == {r["label"] for r in rows}, "Unmatched cost panel")
    for r in rows:
        c = counts[r["label"]]
        require(set(c) == {"base", "read", "extra"} and set(c["extra"]) == set(ARMS[1:])
                and all(type(i) is int and i >= 0 for i in [c["base"], c["read"], *c["extra"].values()])
                and c["base"] >= 1 and bool(c["read"]) == r["denied"], "Invalid reading counts")
        used = {}
        for a, count in c["extra"].items():
            group = r["groups"][a]
            require(bool(group) == bool(count) and used.setdefault(group, count) == count,
                    "Writer count inconsistent with assigned intervention")
    n = len(rows)
    base = sum(c["base"] for c in counts.values())
    read = sum(c["read"] for c in counts.values())
    writes = {a: sum(c["extra"].get(a, 0) for c in counts.values()) for a in ARMS}
    calls = {a: base + (read if a != "v41" else 0) + writes[a] for a in ARMS}
    return dict(n=n, base=base, extra_read=read, extra_write=writes, total=calls,
                mean={a: round(t/n, 4) for a, t in calls.items()})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("costs", type=Path)
    parser.add_argument("--recover", type=Path, nargs=3, metavar=("ROOT", "OUT", "ASSETS"))
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    if args.recover:
        costs = replay(*args.recover)
        if args.costs.exists():
            require(costs == json.loads(args.costs.read_bytes()), "Unreproducible calls")
        else:
            args.costs.write_text(json.dumps(costs, indent=2) + "\n", encoding="utf-8")
    stats = report(json.loads(args.ledger.read_bytes()), json.loads(args.costs.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed call counts")
    print(stats)
