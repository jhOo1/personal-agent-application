"""Execute the frozen QAMC-P on the historical 16-task transfer, then grade both arms."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference
import qamc_rpeval_reserve_development as historical
from serve_correspondence import generate

MODEL = "qwen3.8-flash"


class Awaiting(Exception):
    pass


def run(base):
    source = base / "rpeval_reserved_development_v1"
    tasks = json.loads((source / "PUBLIC_TASKS.json").read_bytes())
    if len(tasks) != 16 or any("/reserve_dev_v1/" not in uid for uid in tasks):
        raise ValueError("Unexpected development roster")
    module = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    out = module["CORE"].ROOT / "single_development_frozen_system_v2"
    private = out / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    dispatcher = module["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=out, PRIVATE=private)
    # Eight sequential callbacks cover every frozen serving branch.
    pin = dict(service=read_reference()[1], model=MODEL, inputs=sha(tasks),
               implementation=sha(Path(__file__).read_bytes()),
               limits={**{f"Wave{i}": 16 for i in range(8)}, "SingleJudge": 32})
    probe = module["PROBE"]
    with probe.runner_lock(out / "runner.lock"):
        probe.freeze(private / "FROZEN.json", pin)
        dispatch = dispatcher(pin)
        replies, results = {}, {}
        for wave in range(9):
            jobs = {}
            for uid, card in tasks.items():
                def request(stage, wire):
                    if wire["model"] != MODEL:
                        raise ValueError("Unexpected serving model")
                    key = (uid, stage, sha(wire))
                    if key in replies:
                        return replies[key]
                    jobs[uid, stage] = wire
                    raise Awaiting
                task = dict(query=card["query"], current_context=card["current_context"], facts=card["fixed_facts"])
                sources = [{k: m[k] for k in ("memory_id", "text")} for m in card["memories"]]
                try:
                    results[uid] = generate(task, sources, request)
                except Awaiting:
                    pass
            if not jobs:
                break
            if wave == 8:
                raise RuntimeError("Unexpected serving depth")
            assert len(jobs) <= pin["limits"][f"Wave{wave}"]
            groups = {}
            for key, wire in jobs.items():
                setting = (wire["max_tokens"], wire["temperature"])
                groups.setdefault(setting, {})[key] = wire
            for index, (_, group) in enumerate(sorted(groups.items())):
                tag = f"Wave{wave}Batch{index}"
                module["ENGINE"].CAP[tag] = len(group)
                for key, receipt in dispatch.stage(tag, group).items():
                    replies[(*key, sha(jobs[key]))] = receipt
        assert set(results) == set(tasks)
        probe.freeze(private / "ANSWERS.json", results)
        score_results(source, tasks, results, private, dispatch, probe)


def score_results(source, tasks, results, private, dispatch, probe):
    refs = json.loads((source / "EVALUATION_ONLY.json").read_bytes())
    old = json.loads((source / "RESULT_ROWS.json").read_bytes())
    answers = {(u, "QAMC"): r["answer"] for u, r in results.items() if r["status"] == "OK"}
    for row in old:
        if row["method"] == "RPR_PAPER_FULL" and row["statuses"].get("Actor") == "OK":
            answers[row["uid"], "RP"] = row["generation"]["Actor"]
    wires = {k: dict(historical.evaluate_request(refs[k[0]], a), model=MODEL) for k,a in answers.items()}
    grades = {}
    for key, receipt in dispatch.stage("SingleJudge", wires).items():
        try:
            grades[key] = historical.GRADER.ext.parse_score(parse_object(receipt["answer"]), 1, False)["matched"] if receipt["status"] == "OK" else None
        except (KeyError, ValueError, TypeError):
            grades[key] = None
    paired = [u for u in tasks if all(grades.get((u,a)) in (0,1) for a in ("QAMC","RP"))]
    summary = dict(assigned=len(tasks), paired=len(paired), model=MODEL,
                   matched={a:sum(grades[u,a] for u in paired) for a in ("QAMC","RP")},
                   paired_outcomes=dict(Counter(f"{grades[u,'QAMC']}/{grades[u,'RP']}" for u in paired)),
                   arm_totals={a: dict(Counter(str(grades.get((u,a))) for u in tasks)) for a in ("QAMC","RP")},
                   generation_status=dict(Counter(r["status"] for r in results.values())),
                   dispatch=dispatch.stats)
    families = {}
    for uid, task in tasks.items():
        family = sha([task[k] for k in ("query", "current_context", "fixed_facts")])
        families.setdefault(family, {})[uid.split("/")[-2]] = uid
    assert len(families) == 8 and all(set(f) == {"explicit", "implicit"} for f in families.values())
    pair_counts = {}
    for arm in ("QAMC", "RP"):
        counts = Counter()
        for family in families.values():
            values = [grades.get((family[track], arm)) for track in ("explicit", "implicit")]
            counts["fail" if 0 in values else "unknown" if None in values else "pass"] += 1
        pair_counts[arm] = dict(counts)
    summary["explicit_implicit_joint"] = pair_counts
    probe.freeze(private / "SETTLED.json", dict(summary=summary, scores=[[*k,v] for k,v in grades.items()]))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored_base", type=Path)
    parser.add_argument("--grade-settled-generation", action="store_true")
    args = parser.parse_args()
    base = args.restored_base.resolve()
    if args.grade_settled_generation:
        module = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
        out = module["CORE"].ROOT / "single_development_frozen_system_v2"
        private = out / "private"
        source = base / "rpeval_reserved_development_v1"
        tasks = json.loads((source / "PUBLIC_TASKS.json").read_bytes())
        with module["PROBE"].runner_lock(out / "runner.lock"):
            pin = json.loads((private / "FROZEN.json").read_bytes())
            assert pin["inputs"] == sha(tasks) and pin["service"] == read_reference()[1]
            results = json.loads((private / "ANSWERS.json").read_bytes())
            assert set(results) == set(tasks) and len(tasks) == 16
            cls = module["Dispatch"]
            cls.__init__.__globals__.update(RUN=out, PRIVATE=private)
            score_results(source, tasks, results, private, cls(pin), module["PROBE"])
    else:
        run(base)
