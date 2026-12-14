"""A new stochastic run on the 52 routed inputs. Original scores stay immutable."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import support
import advice
from paired_jobs import b, options, run_jobs, ask, wire, FINGERPRINT
from confirmation_results import require
from support_results import POLICY

NAME = "advice-retest-v1"
LOCK = b.fill.sha([POLICY, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                             for f in (__file__, advice.__file__)]])
ARMS = ("v41", "empty", "support")


class Fresh:
    """Isolate even task-only planning and grading from the development cache."""
    def __init__(self, client):
        self.client = client

    def ask(self, slot, stage, req):
        return self.client.ask(f"{NAME}/{slot}", stage, req)


def run(client, label, task, sources, row, assets):
    client = Fresh(client)
    answers, requests = {}, {}
    # Alternate acquisition order. Collect all answers before calling the grader.
    def baseline():
        answers["v41"], _ = advice.control(client, label, task, sources)

    first = int(b.fill.sha(label)[0], 16) % 2
    if first:
        baseline()
    _, packet, _ = support.compile_policy(client, label, task, sources)
    instruction, view = support.action.writer(packet, "use")
    empty = dict(view, decisions=[dict(d, evidence=[]) for d in view["decisions"]])
    for name in sorted(("empty", "support"), key=lambda a: b.fill.sha([label, a])):
        data = empty if name == "empty" else view
        req = wire(instruction, data, 8192)
        requests[name] = b.fill.sha(req)
        answers[name] = ask(client, f"{label}/writer", "Write-exclusion", req)
    if not first:
        baseline()
    metrics = {a: advice.grade(row, answers[a], assets, client) for a in ARMS}
    require(all(None not in scores.values() for scores in metrics.values()), "Missing grade")
    return dict(requests=requests, answers={k: b.fill.sha(v) for k, v in answers.items()},
                scores=metrics, edges=sum(len(d["evidence"]) for d in view["decisions"]))


def main(args):
    require(support.LOCK == POLICY, "Policy drift")
    cases = advice.cases(args.assets)
    questions = sorted({v[0]["query"] for v in cases.values()})
    require(len(questions) == 20 and len(cases) == 52, "Wrong route")
    jobs = {label: b.fill.sha([LOCK, *v]) for label, v in cases.items()}
    print(LOCK, flush=True)
    run_jobs(args, NAME, jobs, lambda c, label: run(c, label, *cases[label], args.assets))
    if args.live or args.replay:
        rows = []
        for label, (task, _, ref) in cases.items():
            row = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(row["input"] == jobs[label] and row["policy"] == FINGERPRINT, "Stale trial")
            equal = row["requests"]["empty"] == row["requests"]["support"]
            require(equal == (row["edges"] == 0), "Unexpected intervention")
            if equal:
                require(row["answers"]["empty"] == row["answers"]["support"]
                        and row["scores"]["empty"] == row["scores"]["support"], "Unpaired answers")
            positions = len(ref["persona"]) if isinstance(ref["persona"], list) else 1
            rows.append(dict(label=label, question=questions.index(task["query"]),
                             positions=positions, scores=row["scores"], edges=row["edges"]))
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, rows=rows))
        for a in ARMS:
            print(a, {k: sum(r["scores"][a][k] for r in rows) for k in advice.FIELDS})


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
