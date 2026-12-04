"""Send previously generated guidance to the same native writer on mutual KEEP decisions."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from single_writer_exposure import PROMPTS, MODEL, core, historical, parse_object, read, read_reference, sha


def run(base):
    module = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    root = module["CORE"].ROOT
    prior = root / "single_paired_action_transfer_v1"
    src = base / "rpeval_reserved_development_v1"
    tasks = read(src / "PUBLIC_TASKS.json")
    assert len(tasks) == 16 and read(prior / "private/FROZEN.json")["inputs"] == sha(tasks)
    reasons = defaultdict(dict)
    for file in sorted(prior.glob("Admission/visible/*/record.json")):
        record = read(file)
        if record["status"] != "OK":
            continue
        choice = parse_object(read(file.with_name("response.json"))["answer"])
        if choice["decision"] == "KEEP" and isinstance(choice["reason"], str) and choice["reason"].strip():
            unit = record["unit"]
            reasons[unit["root_id"]][unit["method"]] = choice["reason"]
    jobs = {}
    for uid, choices in reasons.items():
        if set(choices) != {"ordinary", "action"}:
            continue
        task = tasks[uid]
        assert not task["current_context"] and not task["fixed_facts"] and len(task["memories"]) == 1
        for arm, reason in choices.items():
            payload = core.render(PROMPTS["empty_writer"], {
                "QUESTION": task["query"], "PERSONAS": json.dumps([task["memories"][0]["text"]], ensure_ascii=False),
                "INTENTS": reason})
            jobs[uid, arm] = core.text_request("You are a helpful assistant", payload, cap=4096)
    assert len(jobs) == 14
    private = root / "single_action_guidance_writer_v1/private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    pin = dict(service=read_reference()[1], requests=sha([sha(jobs[k]) for k in sorted(jobs)]),
               limits={"Writer":len(jobs), "SingleJudge":len(jobs)})
    cls = module["Dispatch"]
    cls.__init__.__globals__.update(RUN=private.parent, PRIVATE=private)
    probe = module["PROBE"]
    with probe.runner_lock(private.parent/"runner.lock"):
        probe.freeze(private/"FROZEN.json", pin)
        dispatch = cls(pin)
        answers = dispatch.stage("Writer", jobs)
        refs = read(src/"EVALUATION_ONLY.json")
        grades = dispatch.stage("SingleJudge", {k:dict(historical.evaluate_request(refs[k[0]],r["answer"]),model=MODEL)
            for k,r in answers.items() if r["status"]=="OK"})
        scores = {}
        for k,r in grades.items():
            try:
                scores[k] = historical.GRADER.ext.parse_score(parse_object(r["answer"]),1,False)["matched"] if r["status"]=="OK" else None
            except (ValueError,KeyError,TypeError):
                scores[k] = None
        baseline = {(u,a):n for u,a,n in read(root/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
        patterns=Counter()
        for uid in {u for u,_ in jobs}:
            pattern = (historical.LABELS[refs[uid]["intent_type"]], baseline[uid,"KEEP"],
                       scores.get((uid,"ordinary")),scores.get((uid,"action")))
            patterns[pattern]+=1
        result=dict(assigned=len(jobs)//2,native_ordinary_action=[[*k,n] for k,n in sorted(patterns.items(),key=str)],
                    writer_status=dict(Counter(r["status"] for r in answers.values())),
                    judge_status=dict(Counter(r["status"] for r in grades.values())))
        probe.freeze(private/"SETTLED.json",result)
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path)
    run(parser.parse_args().base.resolve())
