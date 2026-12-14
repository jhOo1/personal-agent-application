"""Recover the denial and source counts on two development panels without a new call."""
import argparse
import json
import os
from pathlib import Path

from advice_retest_results import FIELDS
from confirmation_results import HERE, require

PANELS = ("advice_retest", "frontier")


def read(name):
    return json.loads((HERE / (name + ".json")).read_bytes())["rows"]


def recover(root, out, assets):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(root.resolve() / "token-cache")
    import advice_retest as first
    import frontier_run as second
    from paired_jobs import b, local_client, wire
    from qamc import source_exception as policy

    recovered = {}
    for name, run, key, panel in (
        ("advice_retest", first, "requests", second.advice.cases(assets)),
        ("frontier", second, "views", second.sample.assignments(assets)),
    ):
        client = run.Fresh(local_client(out))
        observed = {r["label"]: r for r in read(name)}
        require(set(observed) == set(panel), "Development sample changed")
        masks = {}
        for label, case in panel.items():
            task, history, _ = case[-3:]
            receipt = json.loads((out / run.NAME / (label + ".json")).read_bytes())
            require(receipt["scores"] == observed[label]["scores"], "Changed grade")
            answer, meta = second.advice.control(client, label, task, history)
            require(b.fill.sha(answer) == receipt["answers"]["v41"], "Changed incumbent")
            _, packet, _ = second.support.compile_policy(client, label, task, history)
            req = wire(*second.support.action.writer(packet, "use"), 8192)
            require(b.fill.sha(req) == receipt[key]["support"], "Changed support input")
            action = meta["action"]
            require(action in policy.EMPTY | {"SPECIALIST_COMPACT", "NATIVE_OPEN", "KEEP"}, "Unknown route")
            used = len(policy.sources(packet))
            masks[label] = dict(denied=policy.denied(action), sources=used)
        recovered[name] = masks
    return recovered


def report(masks):
    require(set(masks) == set(PANELS), "Changed development samples")
    results = {}
    for name in PANELS:
        entries, decisions = read(name), masks[name]
        require({r["label"] for r in entries} == set(decisions), "Unmatched mask")
        results[name] = {}
        for arm in ("v41", "single", "any_source", "support"):
            pairs = []
            for r in entries:
                mask = decisions[r["label"]]
                k, denied = mask["sources"], mask["denied"]
                require(type(k) is int and 0 <= k <= r["positions"] and type(denied) is bool,
                        "Malformed reader decision")
                use = arm == "support" or (denied and (arm == "single" and k == 1
                                                       or arm == "any_source" and k > 0))
                base = r["scores"]["v41"]
                after = r["scores"]["support"] if use else base
                pairs.append((use, after["Macro"] - base["Macro"], after))
            results[name][arm] = dict(n=len(entries), positions=sum(r["positions"] for r in entries),
                                      changes=sum(int(u) for u, _, _ in pairs),
                                      wins=sum(v > 0 for _, v, _ in pairs),
                                      losses=sum(v < 0 for _, v, _ in pairs),
                                      totals={k: sum(m[k] for _, _, m in pairs) for k in FIELDS})
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--recover", type=Path, nargs=3, metavar=("ROOT", "OUT", "ASSETS"))
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    if args.recover:
        recovered = recover(*args.recover)
        if args.ledger.exists():
            require(recovered == json.loads(args.ledger.read_bytes()), "Replay discrepancy")
        else:
            args.ledger.write_text(json.dumps(recovered, indent=2) + "\n", encoding="utf-8")
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed statistics")
    for name, arms in stats.items():
        for a, r in arms.items():
            print(name, a, r["changes"], r["wins"], r["losses"], r["totals"])
