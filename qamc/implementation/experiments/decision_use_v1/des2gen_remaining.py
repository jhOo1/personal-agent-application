"""Collect only explicit multi and implicit single Des2Gen, with a private run directory."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace

import advice
from paired_jobs import HERE, ask, b, options, run_jobs
from routing_check import advice_cases, rpe

NAME = "des2gen_remaining"
GROUPS = {"explicit-multi": 803, "implicit-single": 150}
fill = b.fill


def frozen_writer():
    # Both experiments have modules named run.py. Load only the pinned pure writer.
    raw = (HERE.parent / "rpeval_gap_replay" / "des2gen.py").read_bytes()
    if sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != advice.DECODE_SHA:
        raise ValueError("Changed Des2Gen implementation")
    tree = ast.parse(raw)
    env = dict(fill=fill, re=re, json=json,
               rpe=SimpleNamespace(public_task=lambda view: view))
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets[0].id in ("DECIDE", "WRITE", "CONTEXT"):
            env[node.targets[0].id] = ast.literal_eval(node.value)
    rpe.pure_functions(tree, {"wire", "parse", "generate"}, env)
    return env["generate"]


generate = frozen_writer()


def cases(root, groups=GROUPS):
    if sha256((root / "mgen_evaluator.tex").read_bytes()).hexdigest() != advice.FIGURE:
        raise ValueError("Changed Figure 14 rubric")
    counts, positions = Counter(), Counter()
    for label, task, sources, row in advice_cases(root / "rp.zip"):
        group = label.rsplit("-", 1)[0]
        if group not in groups:
            continue
        implicit = group.startswith("implicit-")
        key = "implicit_persona" if implicit else "persona"
        view = rpe.rpeval_public({"question": row["question"], key: row[key]}, "", implicit=implicit)
        n = len(row["persona"]) if isinstance(row["persona"], list) else 1
        if (len(view.memories) != n or (n == 1) != group.endswith("-single")
                or view.query != task["query"] or view.current_context or view.fixed_facts
                or [(m.memory_id, m.text) for m in view.memories] !=
                [(s["memory_id"], s["text"]) for s in sources]):
            raise ValueError("Invalid public view " + label)
        counts[group] += 1
        positions[group] += n
        # The pinned prompt varies by evidence type only, irrespective of cardinality.
        yield label, (view, "implicit_multi" if implicit else "explicit_single", row)
    if counts != {g: 150 for g in groups} or positions != groups:
        raise ValueError("Incomplete splits")


def collect(client, label, case, root):
    view, context, row = case
    trace = []

    class Scoped:
        def ask(self, slot, stage, req):
            trace.append([stage, fill.sha(req)])
            return client.ask(f"{NAME}/{label}/{slot}", stage, req)

    scoped = Scoped()

    def request(stage, wire, attempt=0):
        cap = {"Selector": 8192, "Actor": 16384}[stage]
        return ask(scoped, f"writer/{attempt}", stage, dict(wire, max_tokens=cap))

    answer = generate(view, context, request)
    scores = advice.grade(row, answer, root, scoped)
    n = len(view.memories)
    hits = scores["Micro"]
    # As in the original replay, retain valid accuracy even if a holistic field is absent.
    if type(hits) is not int or not 0 <= hits <= n or scores["Macro"] != int(hits == n):
        raise ValueError("Incomplete or inconsistent grades " + label)
    return dict(method="Des2Gen", model=fill.ACTIVE, label=label, task=fill.sha(row),
                positions=n, answer_sha256=fill.sha(answer), scores=scores, trace=trace)


def main():
    args = options(argparse.ArgumentParser(description=__doc__)).parse_args()
    roster = dict(cases(args.root))
    lock = [advice.DECODE_SHA, advice.FIGURE, fill.ACTIVE, fill.SOURCE] + [
        sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for p in (__file__, advice.__file__, rpe.__file__)]
    jobs = {k: fill.sha([lock, k, row, context]) for k, (_, context, row) in roster.items()}
    run_jobs(args, NAME, jobs, lambda client, label: collect(client, label, roster[label], args.root))


if __name__ == "__main__":
    main()
