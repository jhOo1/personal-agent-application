"""Compare task-only and source-aware delegation, with identical frozen writer endpoints."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from single_writer_exposure import core, parse_object, read, read_reference, sha


PROMPT = """Decide whether a personal assistant should expose one user-history record to the answer writer.
Identify the concrete decision delegated by the current request, its beneficiary, and any decision already fixed by the request.
KEEP if history can legitimately change the choice, implementation, or feasibility of the requested deliverable for this beneficiary.
EMPTY if history would redirect the objective, change another person's decision without authority, or has no bearing on this choice.
If the record is supplied, decide for that particular record. If it is withheld, decide from the request alone whether to open the history channel.
Return a JSON object with decision (KEEP or EMPTY) and a brief reason. Do not answer the request."""


def run(base):
    module = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    root = module["CORE"].ROOT
    src = base / "rpeval_reserved_development_v1"
    tasks = read(src / "PUBLIC_TASKS.json")
    previous = root / "single_writer_exposure_v1/private"
    prior = read(previous / "FROZEN.json")
    assert sha(tasks) == prior["inputs"] and len(tasks) == 16 and prior["service"] == read_reference()[1]
    jobs = {}
    for uid, task in tasks.items():
        assert not task["fixed_facts"] and not task["current_context"] and len(task["memories"]) == 1
        for arm in ("TASK", "RECORD"):
            record = task["memories"][0]["text"] if arm == "RECORD" else None
            jobs[uid, arm] = core.text_request(PROMPT, dict(request=task["query"], record=record), cap=2048)
    out = root / "single_delegated_choice_v1"
    private = out / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    cls = module["Dispatch"]
    cls.__init__.__globals__.update(RUN=out, PRIVATE=private)
    probe = module["PROBE"]
    pin = dict(service=prior["service"], inputs=prior["inputs"], limits={"Decide":32},
               requests=sha([sha(w) for w in jobs.values()]), fallback="EMPTY")
    with probe.runner_lock(out / "runner.lock"):
        probe.freeze(private / "FROZEN.json", pin)
        responses = cls(pin).stage("Decide", jobs)
        choices, invalid = {}, Counter()
        for key, r in responses.items():
            try:
                value = parse_object(r["answer"])["decision"] if r["status"] == "OK" else None
                if value not in ("EMPTY", "KEEP"):
                    raise ValueError
            except (KeyError, ValueError, TypeError):
                value = "EMPTY"
                invalid[key[1]] += 1
            choices[key] = value
        probe.freeze(private / "CHOICES.json", [[*k,v] for k,v in choices.items()])
        scores = {(u,a):v for u,a,v in read(previous / "SETTLED.json")["grades"]}
        assert all(scores.get((u,a)) in (0,1) for u in tasks for a in ("EMPTY","KEEP"))
        families = defaultdict(list)
        for uid, task in tasks.items():
            families[task["query"]].append(uid)
        assert len(families) == 8 and all(len(us)==2 for us in families.values())
        modes = ("EMPTY","KEEP","TASK","RECORD")
        result = {}
        for mode in modes:
            arm = {u: choices.get((u,mode),mode) for u in tasks}
            result[mode] = dict(match=sum(scores[u,arm[u]] for u in tasks),
                                both=sum(all(scores[u,arm[u]] for u in us) for us in families.values()),
                                opened=sum(a=="KEEP" for a in arm.values()))
        result["different_choice"] = sum(choices[u,"TASK"]!=choices[u,"RECORD"] for u in tasks)
        result["invalid_logical"] = dict(invalid)
        result["query_oracle"] = sum(max(sum(scores[u,a] for u in us) for a in ("EMPTY","KEEP")) for us in families.values())
        result["item_oracle"] = sum(max(scores[u,a] for a in ("EMPTY","KEEP")) for u in tasks)
        probe.freeze(private / "SETTLED.json",result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("restored_base",type=Path)
    run(p.parse_args().restored_base.resolve())
