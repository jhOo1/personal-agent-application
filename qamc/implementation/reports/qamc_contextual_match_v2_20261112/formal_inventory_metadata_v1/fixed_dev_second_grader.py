"""Grade only previously unmatched GPT-4.1 payloads on the frozen 16-task development transfer."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference
import qamc_rpeval_reserve_development as historical


def read(path):
    return json.loads(path.read_bytes())


def matched(answer):
    try:
        return historical.GRADER.ext.parse_score(parse_object(answer), 1, False)["matched"]
    except (KeyError, ValueError, TypeError):
        return None


def run(base):
    src = base / "rpeval_reserved_development_v1"
    tasks, refs, rows = [read(src / name) for name in ("PUBLIC_TASKS.json", "EVALUATION_ONLY.json", "RESULT_ROWS.json")]
    assert len(tasks) == 16 and all("/reserve_dev_v1/" in u for u in tasks)
    lib = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    root = lib["CORE"].ROOT
    prior = root / "single_development_frozen_system_v2/private"
    ours = read(prior / "ANSWERS.json")
    qwen = {(u,a):v for u,a,v in read(prior / "SETTLED.json")["scores"]}
    answers = {(u,"QAMC"):v["answer"] for u,v in ours.items() if v["status"]=="OK"}
    archive = {}
    for row in rows:
        u = row["uid"]
        assert u in tasks
        if row["method"]=="RPR_PAPER_FULL" and row["statuses"].get("Actor")=="OK":
            answers[u,"RP"] = row["generation"]["Actor"]
        wire = row["requests"].get("RPEvalJudge")
        if wire and wire["model"]=="gpt-4.1":
            v = (matched(row["grading"]["RPEvalJudge"]) if row["statuses"].get("RPEvalJudge")=="OK" else None)
            archive.setdefault(sha(wire),set()).add(v)
    jobs = {}
    scores = {}
    for k, ans in sorted(answers.items()):
        wire = historical.evaluate_request(refs[k[0]],ans)
        assert wire["model"]=="gpt-4.1"
        known = archive.get(sha(wire))
        if known is None:
            jobs[k] = wire
        else:
            scores[k] = next(iter(known)) if len(known)==1 else None
    reused = len(scores)
    out = root / "single_development_fixed_second_grader_v1"
    private = out / "private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    cls, probe = lib["Dispatch"], lib["PROBE"]
    cls.__init__.__globals__.update(RUN=out,PRIVATE=private)
    pin = dict(service=read_reference()[1], roster=sha(tasks), inputs=sha(list(jobs.values())), limits={"DevGrade":len(jobs)})
    with probe.runner_lock(out/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatch=cls(pin)
        receipts=dispatch.stage("DevGrade",jobs,score=True)
        for k,r in receipts.items():
            scores[k]=matched(r["answer"]) if r["status"]=="OK" else None
        table=defaultdict(Counter)
        for u in tasks:
            c=table[historical.LABELS[refs[u]["intent_type"]]]
            c["assigned"]+=1
            four=[s.get((u,a)) for s in (qwen,scores) for a in ("QAMC","RP")]
            if all(v in (0,1) for v in four):
                c["common"]+=1
                for name,v in zip(("qwen_qamc","qwen_rp","gpt41_qamc","gpt41_rp"),four):
                    c[name]+=v
                c["qamc_grader_disagreement"]+=four[0]!=four[2]
                c["rp_grader_disagreement"]+=four[1]!=four[3]
        result=dict(answers=len(answers),historical_payload_matches=reused, dispatch=dispatch.stats,
                    status=dict(Counter(r["status"] for r in receipts.values())), strata=table)
        probe.freeze(private/"SETTLED.json",dict(result=result,scores=[[*k,v] for k,v in scores.items()]))
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
