"""Recover immutable answers to all advice interventions and regrade each independently."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import json
import os

import unified_run as run
import unified_results as prior
import profile_completion_run as completion
import exception_run as second
from paired_jobs import b, local_client, options, run_jobs, FINGERPRINT
from confirmation_results import require
from support_results import load
from routing_check import advice_cases
from soft_recovery import retry_writer


MODELS = ("glm-5.3-flash", "deepseek-flash")
NAME = "integrated-advice-judge-1"
LOCK = b.fill.sha([run.LOCK, completion.LOCK,
                   sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    require(prior.LOCK == run.LOCK, "Changed unified policy")
    cache = local_client(args.out)
    _, mapping = completion.sample(args.assets, args.out)
    source = load("profile_completion")
    require(mapping == source["roster"], "Changed task assignment")
    order = load("priority")
    panel, _ = prior.priority.project(prior.priority.complete.reconstruct(source), order, "both")
    general = load("unified")
    cases, parents = run.prepare(args, cache)
    prior.validate(general, set(cases))
    modules = dict(advice_retest=run.parent, frontier=second.prior, exception=second,
                   completion=completion)
    assignments = {k: (task, history, ref)
                   for k, task, history, ref in advice_cases(args.assets / "rp.zip")}
    roster = {}
    for r in panel:
        key, wave = r["label"], r["wave"]
        if key not in cases and not r["changed"]:
            continue
        task, history, ref = assignments[key]
        mod = modules[wave]
        st = mod.Fresh(cache)
        raw = json.loads((args.out / mod.NAME / (key + ".json")).read_bytes())
        if wave == "completion":
            require(raw["input"] == b.fill.sha([mod.LOCK, key, assignments[key]]) and
                    raw["policy"] == FINGERPRINT and raw["scores"] == r["scores"], "Completion drift")
        old, meta = run.advice.control(st, key, task, history)
        hashes = raw["answers"]
        require(b.fill.sha(old) == (hashes[0] if isinstance(hashes, list) else hashes["v41"]),
                "Wrong original answer")
        if wave == "advice_retest":
            req = run.policy.request(run.Scope(cache, cache), key, task, history, run.policy.Incumbent())
            snapshot = json.loads((args.out / run.NAME / (key + ".json")).read_bytes())
            require(snapshot["input"] == b.fill.sha([run.LOCK, key, cases[key], parents[key]]) and
                    snapshot["policy"] == FINGERPRINT and snapshot["scores"] == general["rows"][key]["scores"]
                    and snapshot["request"] == b.fill.sha(req), "Mismatched general packet")
            if snapshot["origin"] == "new":
                new = retry_writer(cache, run.NAME + "/" + key + "/writer", "Write-exclusion", req)
            else:
                new = run.ask(st, key + "/writer", "Write-exclusion", req)
            expected = snapshot["answer"]
        else:
            require(meta["action"] == order[key]["action"], "Different original route")
            state = run.policy.Incumbent(**order[key])
            req = run.policy.request(st, key, task, history, state)
            suffix = "/writer" if wave == "frontier" else "/write"
            new = retry_writer(st, key + suffix, "Write-exclusion", req)
            expected = (hashes[1] if wave == "completion" else
                        hashes["support"] if wave == "frontier" else hashes["one_record"])
        require(b.fill.sha(new) == expected, "Wrong candidate answer")
        roster[key + "_v41"] = (ref, old)
        roster[key + "_candidate"] = (ref, new)
    require(len(roster) == 172, "Unexpected changed set")
    return roster


def grade(args, model, roster):
    name = NAME + "-" + model
    jobs = {k: b.fill.sha([LOCK, model, k, roster[k]])
            for k in sorted(roster, key=lambda label: b.fill.sha([name, label]))}

    class Reader:
        def __init__(self, client):
            self.client = client

        def ask(self, slot, stage, req):
            require(stage in ("DetailedJudge", "Figure14Judge", "JudgeField") and
                    req["model"] == b.fill.SOURCE, "Only the original evaluation calls are permitted")
            return self.client.ask(name + "/" + slot, stage, req)

    def evaluate(client, label):
        ref, text = roster[label]
        scores = run.advice.grade(ref, text, args.assets, Reader(client))
        require(None not in scores.values(), "Incomplete grade")
        return dict(model=model, scores=scores, answer=b.fill.sha(text))

    with patch.object(b.fill, "ACTIVE", model):
        run_jobs(args, name, jobs, evaluate)
    data = {}
    if args.replay or args.live:
        for key, digest in jobs.items():
            row = json.loads((args.out / name / (key + ".json")).read_bytes())
            require(row["input"] == digest and row["policy"] == FINGERPRINT and row["model"] == model
                    and row["answer"] == b.fill.sha(roster[key][1]), "Changed rating")
            label, arm = key.rsplit("_", 1)
            data.setdefault(label, {})[arm] = row["scores"]
    return data


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    roster = prepare(args)
    print(LOCK, b.fill.sha(roster), len(roster), flush=True)
    results = {model: grade(args, model, roster) for model in MODELS}
    if args.save and (args.replay or args.live):
        b.fill.save(args.save, dict(version=LOCK, judges=results))
