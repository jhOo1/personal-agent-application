"""RPEval development check on all 52 requests the proposed dispatch can change."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
import os

from paired_jobs import (HERE, FINGERPRINT, ask, b, options, restrict, run_jobs, write)
from routing_check import advice_cases, eligible, rpe

FIELDS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
ARMS = ("v41", "scoped", "bound")
FIGURE = "0730f4b4677920abbff2cc184e56e4eddb6a5c036e6b575e00eb1bb6e3d72f1c"
NAME = "advice52"


def decoder():
    # Reuse the exact single-preference decoder without importing the other
    # experiment's command-line entry point (also named run.py).
    raw = (HERE.parent / "rpeval_gap_replay" / "des2gen.py").read_bytes()
    assert sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == DECODE_SHA
    env = dict(FIELDS=FIELDS, isfinite=isfinite, rpe=rpe)
    rpe.pure_functions(ast.parse(raw), {"decode_single"}, env)
    return env["decode_single"]


DECODE_SHA = "9b2641ed937d4572ea271b4b105d2df558712cdbb13abe57c50b8fe32ce414ae"
decode_single = decoder()


def control(client, key, task, sources):
    retries = Counter()
    stages = []

    def submit(stage, req):
        stages.append(stage)
        value = ask(client, f"v41/{key}/{stage}/{retries[stage]}", stage, req)
        return dict(status="OK", answer=value)

    for _ in range(6):
        res = b.fill.entry_render.generate(task, sources, submit)
        if res["status"] == "OK" and res["answer"]:
            return res["answer"], dict(retries=dict(retries), action=res.get("action"))
        retries[stages[-1]] += 1
    raise ValueError("No delivery from the frozen route")


def grade(row, answer, assets, client):
    """Original single or multiple rubric with the gap replay's field completion policy."""
    scores = dict.fromkeys(FIELDS)
    for n in range(2):
        def request(stage, req):
            for size in (16384, 32768):
                try:
                    return ask(client, f"advice-check/grade/{n}", stage, dict(req, max_tokens=size))
                except b.fill.Interrupted as error:
                    if not str(error).startswith("Truncated") or size == 32768:
                        raise

        if isinstance(row["persona"], str):
            req = rpe.single_wire(row, answer, assets / "rp.zip")
            values = decode_single(request("DetailedJudge", req))
            if values["Judge"] is None:
                extra = decode_single(request("JudgeField", rpe._decoder()["clarify"](req)))["Judge"]
                if type(extra) is int:
                    values["Judge"] = extra
        else:
            values = rpe.grade_figure14(row, answer, assets / "mgen_evaluator.tex", request)
        for f in FIELDS:
            if scores[f] is None:
                scores[f] = values[f]
        if None not in scores.values():
            break
    return scores


def cases(assets):
    assert sha256((assets / "mgen_evaluator.tex").read_bytes()).hexdigest() == FIGURE
    selected = {key: (task, sources, row) for key, task, sources, row
                in advice_cases(assets / "rp.zip") if eligible(task, sources)}
    assert Counter(key.rsplit("-", 1)[0] for key in selected) == {
        "explicit-single": 19, "implicit-single": 19, "explicit-multi": 7, "implicit-multi": 7}
    return selected


def readout(out, jobs):
    rows = []
    for label, sha in jobs.items():
        row = json.loads((out / NAME / (label + ".json")).read_bytes())
        assert row["input"] == sha and row["policy"] == FINGERPRINT
        assert row["label"] == label
        if row["same"]:
            assert row["answers"]["scoped"] == row["answers"]["bound"]
            assert row["metrics"]["scoped"] == row["metrics"]["bound"]
        rows.append(row)
    return rows


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    data = cases(args.assets)
    jobs = {k: b.fill.sha(v) for k, v in data.items()}
    if not (args.live or args.replay):
        for _, _, row in data.values():
            if isinstance(row["persona"], str):
                rpe.single_wire(row, "dry", args.assets / "rp.zip")
            else:
                rpe.figure14_wire(row, "dry", args.assets / "mgen_evaluator.tex")
        print("Verified evaluation prompts", len(data))

    def run_one(client, label):
        task, sources, row = data[label]
        key = "rp/" + label
        answer, meta = control(client, key, task, sources)
        packets, info = restrict(client, key, task, sources)
        answers = {"v41": answer}
        for arm in ARMS[1:]:
            answers[arm] = write(client, key, packets, arm)
        # The private evaluation row enters the grader only, after generation is complete.
        metrics = {a: grade(row, y, args.assets, client) for a, y in answers.items()}
        n = len(row["persona"]) if isinstance(row["persona"], list) else 1
        return dict(label=label, positions=n, control=meta, metrics=metrics,
                    answers={a: b.fill.sha(y) for a, y in answers.items()}, **info)

    run_jobs(args, NAME, jobs, run_one)
    if args.replay or args.live:
        rows = readout(args.out, jobs)
        for arm in ARMS:
            s = [row["metrics"][arm] for row in rows]
            print(arm, {f: (sum(v[f] for v in s if v[f] is not None),
                            sum(v[f] is not None for v in s)) for f in FIELDS})


if __name__ == "__main__":
    from pathlib import Path
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    main(p.parse_args())
