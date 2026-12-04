"""Hold archived development estimates fixed; settle the one changed writer and its score."""
import sys
from runpy import run_path
from pathlib import Path

from fresh_rp import generate
from single_writer_exposure import MODEL, historical, parse_object, read, read_reference, sha


def run(base):
    module = run_path(str(base/"scoped_constructive_planning_v1/study.py"))
    root = module["CORE"].ROOT
    src = base/"rpeval_reserved_development_v1"
    cards = read(src/"PUBLIC_TASKS.json")
    assert len(cards)==16 and all("/reserve_dev_v1/" in u for u in cards)
    rows = [r for r in read(src/"RESULT_ROWS.json") if r["method"]=="RPR_PAPER_FULL"]
    old = root/"single_development_frozen_system_v2/private"
    state = read(old/"FROZEN.json")
    assert state["inputs"]==sha(cards) and state["service"]==read_reference()[1]
    jobs = {}
    for row in rows:
        uid=row["uid"]
        card=cards[uid]
        def replay(stage,wire):
            if wire!=row["requests"][stage]:
                assert stage=="Actor" and len(row["compiled"]["aggregation"][0]["tied"])>1
                jobs[uid,"RP"]=wire
                return dict(status="QUEUED",answer=None)
            return dict(status=row["statuses"][stage],answer=row["generation"].get(stage))
        task=dict(query=card["query"],facts=card["fixed_facts"],current_context=card["current_context"])
        generate(task,card["memories"],replay)
    assert len(jobs)==1
    out=root/"single_rp_constant_tie_v1"
    private=out/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    cls=module["Dispatch"]
    cls.__init__.__globals__.update(RUN=out,PRIVATE=private)
    pin=dict(service=state["service"],request=sha(next(iter(jobs.values()))),limits={"Actor":1,"SingleJudge":1})
    probe=module["PROBE"]
    with probe.runner_lock(out/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatch=cls(pin)
        actors=dispatch.stage("Actor",jobs)
        refs=read(src/"EVALUATION_ONLY.json")
        judges={k:dict(historical.evaluate_request(refs[k[0]],r["answer"]),model=MODEL)
                for k,r in actors.items() if r["status"]=="OK"}
        grades=dispatch.stage("SingleJudge",judges)
        key=next(iter(jobs))
        prev={(u,a):v for u,a,v in read(old/"SETTLED.json")["scores"]}
        value=None
        if key in grades and grades[key]["status"]=="OK":
            try:
                value=historical.GRADER.ext.parse_score(parse_object(grades[key]["answer"]),1,False)["matched"]
            except (KeyError,TypeError,ValueError):
                pass
        summary=dict(changed_actor_requests=1,old_match=prev.get(key),new_match=value,
                     actor_status=actors[key]["status"],grade_status=grades.get(key,{}).get("status"))
        probe.freeze(private/"SETTLED.json",summary)
        print(summary)


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
