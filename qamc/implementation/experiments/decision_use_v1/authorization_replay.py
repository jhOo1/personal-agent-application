"""Recompile all requested extra writer inputs against the frozen controller without API calls."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch
import json

import controller_audit as audit
import authorized_action as actions
from confirmation_results import require
from paired_jobs import b


def check_action(control, records, request, counts):
    if request is None:
        require(control.render() is None, "A keep decision unexpectedly triggered a call")
        return
    count = counts[control.path]
    count["calls"] += 1
    count["uses"] += len(control.uses)
    count["without_sources"] += int(not control.uses)
    ids = [r["memory_id"] for r in records]
    require(control.restrict(ids).render() == request, "Changed writer request")
    # With the current inspection fixed, is the next call still needed without evidence?
    bare = control.restrict([]).render()
    count["empty_keeps_call"] += int(bare is not None)
    count["empty_same_input"] += int(bare == request)
    count["multi_use"] += int(len(control.sources) < len(control.uses))
    targets = defaultdict(set)
    directions = defaultdict(set)
    for u in control.uses:
        targets[u.source].add(u.target)
        directions[u.source].add(u.purpose)
    shared = {s for s, ds in targets.items() if len(ds) > 1}
    count["several_decisions"] += int(bool(shared))
    count["different_directions"] += int(any(len(directions[s]) > 1 for s in shared))
    count["shared_sources"] += len(shared)
    for src in shared:
        for target in targets[src]:
            reduced = control.withdraw(src, target)
            require(reduced.sources == control.sources, "Unintended source deletion")
            after = json.loads(reduced.render()["messages"][1]["content"])["decisions"]
            before = json.loads(request["messages"][1]["content"])["decisions"]
            for d in before:
                if d["index"] == target:
                    d["evidence"] = [e for e in d["evidence"] if e["source"] != src]
            require(after == before and reduced.render() != request, "Change outside target decision")
            count["local_withdrawals"] += 1
    for i, src in enumerate(ids):
        allowed = set(ids) - {src}
        step = control.restrict(allowed)
        require(step.sources == control.sources - {src}, "Failed to remove a source")
        require(step.restrict(ids) == step, "A discarded use returned")
        other = set(ids[i % 2::2])
        require(step.restrict(other) == control.restrict(allowed & other), "Restrictions did not compose")
        result = step.render()
        if src in control.sources:
            require(result != request, "A selected source could not be withdrawn")
            count["removed"] += 1
            count["cancelled"] += int(result is None)
        else:
            require(result == request, "Unselected source affected writer serialization")
            count["unaffected"] += 1


def replay(args):
    counts = defaultdict(Counter)
    original_plan, original_review = audit.control.plan, audit.control.review

    def planning(c, k, task, h, state):
        spec = original_plan(c, k, task, h, state)
        action = actions.authorize(spec.action, spec.writer, task, h, state.draft)
        check_action(action, h, spec.writer, counts)
        return spec

    def review(c, k, spec, h, draft):
        step = original_review(c, k, spec, h, draft)
        action = actions.authorize(step.path, step.editor, spec.view["assignment"], h, draft)
        check_action(action, h, step.editor, counts)
        return step

    with patch.object(audit.control, "plan", planning), patch.object(audit.control, "review", review):
        audit.main(args)
    actual = {p: c["calls"] for p, c in counts.items()}
    require(actual == dict(check=133, personal=27, edit=234, reconsider=34,
                           compile=1298, check_authority=29), "Changed dispatch population")
    return {p: dict(counts[p]) for p in sorted(counts)}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for key in ("root", "out", "assets", "letters"):
        p.add_argument(key, type=Path)
    p.add_argument("--output", type=Path)
    p.set_defaults(screen=False, save=None)
    args = p.parse_args()
    result = replay(args)
    if args.output:
        b.fill.save(args.output, result)
    else:
        require(result == audit.load("authorization_replay"), "Different projection counts")
    print(json.dumps(result, indent=2))
