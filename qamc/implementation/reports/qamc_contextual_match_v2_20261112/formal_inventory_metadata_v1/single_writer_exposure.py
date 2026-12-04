"""Paired single-preference exposure intervention using the native advice writer."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from single_development_run import historical, MODEL, parse_object, sha, read_reference
from serve_specialist import PROMPTS, core


def read(path):
    return json.loads(path.read_bytes())


def receipt_pool(run, service, pattern):
    pool = {}
    for path in sorted(run.glob(pattern + "/visible/*/record.json")):
        row = read(path)
        if row["reference_config_sha256"] == service:
            pool.setdefault(row["request_sha256"], dict(
                status=row["status"],
                answer=read(path.with_name("response.json"))["answer"] if row["status"] == "OK" else None))
    return pool


def resolve(wires, pool, dispatch, stage):
    fresh = {k: wire for k, wire in wires.items() if sha(wire) not in pool}
    receipts = dispatch.stage(stage, fresh)
    return {k: pool.get(sha(wire)) or receipts[k] for k, wire in wires.items()}


def run(base):
    module = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    root = module["CORE"].ROOT
    previous = root / "single_development_frozen_system_v2"
    out = root / "single_writer_exposure_v1"
    private = out / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    source = base / "rpeval_reserved_development_v1"
    tasks = read(source / "PUBLIC_TASKS.json")
    assert len(tasks) == 16 and all("/reserve_dev_v1/" in uid for uid in tasks)
    service = read_reference()[1]
    prior = read(previous / "private/FROZEN.json")
    assert prior["inputs"] == sha(tasks) and prior["service"] == service
    wires = {}
    for uid, task in tasks.items():
        assert not task["current_context"] and not task["fixed_facts"] and len(task["memories"]) == 1
        for arm in ("EMPTY", "KEEP"):
            texts = [] if arm == "EMPTY" else [task["memories"][0]["text"]]
            text = core.render(PROMPTS["empty_writer"], dict(QUESTION=task["query"],
                               PERSONAS=json.dumps(texts, ensure_ascii=False), INTENTS="None"))
            wires[uid, arm] = core.text_request("You are a helpful assistant", text, cap=4096)
    pin = dict(service=service, inputs=sha(tasks), writer_requests=sha([sha(w) for w in wires.values()]),
               limits=dict(Writer=32, SingleJudge=32))
    probe = module["PROBE"]
    with probe.runner_lock(out / "runner.lock"):
        probe.freeze(private / "FROZEN.json", pin)
        cls = module["Dispatch"]
        cls.__init__.__globals__.update(RUN=out, PRIVATE=private)
        dispatch = cls(pin)
        answers = resolve(wires, receipt_pool(previous, service, "Wave*"), dispatch, "Writer")
        refs = read(source / "EVALUATION_ONLY.json")
        judges = {k: dict(historical.evaluate_request(refs[k[0]], r["answer"]), model=MODEL)
                  for k, r in answers.items() if r["status"] == "OK"}
        receipts = resolve(judges, receipt_pool(previous, service, "SingleJudge"), dispatch, "SingleJudge")
        scores = {}
        for k, r in receipts.items():
            try:
                scores[k] = historical.GRADER.ext.parse_score(parse_object(r["answer"]), 1, False)["matched"] if r["status"] == "OK" else None
            except (ValueError, KeyError, TypeError):
                scores[k] = None
        counts = Counter()
        for uid in tasks:
            arms = [scores.get((uid, arm)) for arm in ("EMPTY", "KEEP")]
            counts[(historical.LABELS[refs[uid]["intent_type"]], *arms)] += 1
        result = dict(empty_keep_counts=[[*k,v] for k,v in counts.items()],
                      assigned=len(tasks), fresh_logical=dispatch.stats)
        probe.freeze(private / "SETTLED.json", dict(result=result,
                     grades=[[u,a,v] for (u,a),v in scores.items()]))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored_base", type=Path)
    run(parser.parse_args().restored_base.resolve())
