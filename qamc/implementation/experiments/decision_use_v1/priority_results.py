"""Post hoc comparison of two uses of the pre-existing v4.1 intent ordering."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
from qamc import preference_priority as policy
from support_results import load
from confirmation_results import require
import profile_completion_results as complete


def recover(root, out, assets):
    import advice_retest
    import exception_run as ex
    import profile_completion_run as completion
    from paired_jobs import b, local_client
    import runtime_core as core

    os.environ["TIKTOKEN_CACHE_DIR"] = str(root.resolve() / "token-cache")
    cases = {label:(t,s) for label,t,s,_ in ex.prior.sample.advice_cases(assets / "rp.zip")}
    stages = dict(advice_retest=advice_retest, frontier=ex.prior, exception=ex, completion=completion)
    client = local_client(out)

    class Capture:
        def __init__(self):
            self.rank = None

        def ask(self, slot, stage, req):
            text = client.ask(slot, stage, req)
            if stage == "IPE":
                self.rank = text
            return text

    seen = {}
    for row in complete.reconstruct(load("profile_completion")):
        label = row["label"]
        task, sources = cases[label]
        if len(sources) != 1:
            continue
        cap = Capture()
        module = stages[row["wave"]]
        c = module.Fresh(cap)
        answer, meta = ex.prior.advice.control(c, label, task, sources)
        original = json.loads((out/module.NAME/(label+".json")).read_bytes())["answers"]
        require(b.fill.sha(answer) == (original[0] if isinstance(original, list) else original["v41"]),
                "Unmatched control")
        order = None
        if cap.rank:
            values = core.rankings(core.public(task, sources), core.parse_object(cap.rank))
            order = values[sources[0]["memory_id"]]
        action = meta["action"]

        def read():
            return ex.prior.support.compile_policy(c, label, task, sources)[1]
        # Only the unrestricted parent needs a reader when the new gate rejects a case.
        for mode in ("both", "first", "all"):
            kept = policy.replacement(action, order, sources, read, mode)
            expect = row["changed"] and policy.should_read(action, order, len(sources), mode)
            require((kept is not None) == expect, "Changed packet")
        seen[label] = dict(order=order, action=action)
    return seen


def project(rows, data, mode):
    new = []
    reads = []
    for r in rows:
        obs = data.get(r["label"])
        check = bool(obs and policy.should_read(obs["action"], obs["order"], r["positions"], mode))
        if check:
            reads.append(r["label"])
        old = r["scores"]["v41"]
        scores = r["scores"] if check else dict(v41=old, one_record=old)
        new.append(dict(r, changed=check and r["changed"], scores=scores))
    return new, reads


def report(data):
    rows = complete.reconstruct(load("profile_completion"))
    require(set(data) == {r["label"] for r in rows if r["positions"] == 1}, "Unpaired rank")
    for r in rows:
        if r["positions"] == 1:
            obs = data[r["label"]]
            require(set(obs) == {"action", "order"} and obs["action"] in
                    policy.source_exception.EMPTY | {"SPECIALIST_COMPACT","NATIVE_OPEN","KEEP"},
                    "Invalid route")
            require(not r["changed"] or policy.source_exception.denied(obs["action"]), "Unexpected change")
    modes, groups = {}, {}
    for mode in ("all","first","both"):
        new, reads = project(rows, data, mode)
        modes[mode] = dict(reads=len(reads), all=complete.describe(new),
                           comparison=complete.compare(new),
                           split={x:complete.describe([r for r in new if r["label"].startswith(x)])
                                  for x in ("explicit","implicit")})
        # Apply the shortcut to the measured 334-way comparison. No multiple-profile read is needed.
        counts = load("exception_cost")["counts"]
        reading = sum(counts[l]["read"] for l in reads if l in counts)
        writing = sum(counts[l]["extra"]["one_record"] for l in reads if l in counts)
        modes[mode]["calls_334"] = sum(c["base"] for c in counts.values()) + reading + writing
    strata = Counter((v["order"] or "unranked") for v in data.values()
                     if policy.source_exception.denied(v["action"]))
    for name in sorted(strata):
        cells = [r for r in rows if r["changed"] and (data[r["label"]]["order"] or "unranked") == name]
        groups[name] = dict(eligible=strata[name], switched=complete.describe(cells) if cells else None)
    panel = load("exception")["rows"]
    outline = {}
    for name in sorted(strata):
        selected = [r for r in panel if r["groups"]["one_record"]
                    and (data[r["label"]]["order"] or "unranked") == name]
        delta = [r["scores"]["one_record"]["Macro"] - r["scores"]["plan"]["Macro"] for r in selected]
        totals = {a: {f:sum(r["scores"][a][f] for r in selected) for f in complete.FIELDS}
                  for a in ("v41","plan","one_record")}
        outline[name] = dict(n=len(selected), wins=delta.count(1), losses=delta.count(-1), totals=totals)
    require(sum(r["n"] for r in outline.values()) == 67, "Lost paired response")
    return dict(modes=modes, strata=groups, outline=outline)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--recover", type=Path, nargs=3)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    if args.recover:
        ranks = recover(*args.recover)
        if args.ledger.exists():
            require(ranks == json.loads(args.ledger.read_bytes()), "Changed rankings")
        else:
            args.ledger.write_text(json.dumps(ranks, indent=2) + "\n", encoding="utf-8")
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed statistics")
    for label,d in stats["modes"].items():
        print(label, d["reads"], d["all"]["switched"], d["all"]["means"]["one_record"], d["calls_334"])
