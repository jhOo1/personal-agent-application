"""Rebuild source permissions from cached inputs. No API access in this script."""
from argparse import ArgumentParser
from pathlib import Path
import json
from hashlib import sha256

import frontier_run as frontier
import mandate_run as mandate
from paired_jobs import b, local_client, wire
from confirmation_results import require
from qamc import context_rank

LOCK = b.fill.sha([frontier.LOCK, mandate.LOCK,
                   sha256(Path(context_rank.__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])


def features(view):
    require(mandate.policy.needs_review(view), "No preference conflict")
    sets = context_rank.evidence(view)
    role = {r: bool(s) for r,s in sets.items()}
    for allow in (False, True):
        for r in role:
            expected = mandate.policy.project(view, allow or role[r])
            require(context_rank.project(view, allow, r) == expected, "Projection drift")
    return role


def replay(args):
    c = local_client(args.out)
    old = {}
    for label, prompt, view, _ in mandate.panel(args):
        if not mandate.policy.needs_review(view):
            continue
        arms = mandate.prior.policy.interventions(view)
        require(arms["repeat"] == view and arms["none"] == mandate.policy.project(view, False),
                "Unknown early grid")
        old[label] = features(view)
    new = {}
    client = frontier.Fresh(c)
    for label, (_, task, sources, _) in frontier.sample.assignments(args.assets).items():
        _, pkt, _ = frontier.support.compile_policy(client, label, task, sources)
        prompt, view = frontier.support.action.writer(pkt, "use")
        arms, dense, labels = frontier.interventions(task, view, client)
        row = json.loads((args.out / frontier.NAME / (label + ".json")).read_bytes())
        require(dense == row["dense"] and labels == row["labels"], "Reader drift")
        require(row["views"] == {k: b.fill.sha(wire(prompt, v, 8192)) for k,v in arms.items()},
                "Changed writer wire")
        if dense:
            new[label] = features(view)
    return dict(version=LOCK, original=old, additional=new)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path, required=True)
    args = p.parse_args()
    data = replay(args)
    print(LOCK, len(data["original"]), len(data["additional"]))
    b.fill.save(args.save,data)
