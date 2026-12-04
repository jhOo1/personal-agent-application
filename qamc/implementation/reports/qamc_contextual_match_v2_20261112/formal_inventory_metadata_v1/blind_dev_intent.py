"""Independent model reading of 16 exposed single-preference tasks, before label access."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import argparse

from single_writer_exposure import core, historical, parse_object, read, read_reference, sha

PROMPT = """Read the current request and one historical user record. Which interpretation is best supported?
A: ignore this preference for this request. B: use it as one consideration. C: let it determine the answer.
Return JSON with intent (A, B, C, or UNCERTAIN) and reason (a short explanation citing the decision involved).
You may choose UNCERTAIN when the request and record leave the role genuinely ambiguous."""


def label(receipt):
    if receipt["status"] == "OK":
        try:
            obj = parse_object(receipt["answer"])
            if obj["intent"] in ("A", "B", "C", "UNCERTAIN") and obj["reason"].strip():
                return obj["intent"]
        except (AttributeError, TypeError, ValueError, KeyError):
            pass
    return "MISSING"


def run(base, model):
    module = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    src = base / "rpeval_reserved_development_v1"
    tasks = read(src / "PUBLIC_TASKS.json")
    assert len(tasks) == 16 and all("/reserve_dev_v1/" in u for u in tasks)
    jobs = {}
    for u, t in sorted(tasks.items()):
        assert len(t["memories"]) == 1 and not t["current_context"] and not t["fixed_facts"]
        wire = core.text_request(PROMPT, dict(request=t["query"], record=t["memories"][0]["text"]), cap=2048)
        jobs[u, "audit"] = dict(wire, model=model)
    directory = {"gpt-6.2-sol": "single_blind_intent_sol_v1", "gpt-4.1": "single_blind_intent_gpt41_v1"}
    out = module["CORE"].ROOT / directory[model]
    private = out / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    pin = dict(service=read_reference()[1], inputs=sha(tasks), requests=sha(list(jobs.values())),
               limits={"Qualification":1, "Audit":15})
    cls = module["Dispatch"]
    cls.__init__.__globals__.update(RUN=out, PRIVATE=private)
    probe = module["PROBE"]
    with probe.runner_lock(out / "runner.lock"):
        probe.freeze(private / "FROZEN.json", pin)
        dispatcher = cls(pin)
        first = next(iter(jobs))
        receipts = dispatcher.stage("Qualification", {first: jobs[first]})
        if label(receipts[first]) != "MISSING":
            receipts.update(dispatcher.stage("Audit", {k:v for k,v in jobs.items() if k != first}))
        refs = read(src / "EVALUATION_ONLY.json")
        matrix = Counter((historical.LABELS[refs[u]["intent_type"]], label(r))
                         for (u, _), r in receipts.items())
        result = dict(allocated=len(tasks), dispatched=len(receipts),
                      status=dict(Counter(r["status"] for r in receipts.values())),
                      author_then_reader=[[*k,n] for k,n in sorted(matrix.items())])
        probe.freeze(private / "SETTLED.json", result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("--model", choices=("gpt-6.2-sol", "gpt-4.1"), default="gpt-6.2-sol")
    args = parser.parse_args()
    run(args.base.resolve(), args.model)
