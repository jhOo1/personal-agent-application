"""Compare a task-only plan and its absence on the same augmented development packet."""
import json
from pathlib import Path
import sys
from copy import deepcopy
from occasion_source_trial import read, compare_writers, sha


def run(repo, dispatch):
    name = Path(__file__).resolve().parents[1].name
    root = repo/"runs"/name
    old = root/"occasion_source_one_root_v1"
    def first(stage):
        p, = [p for p in (old/stage/"visible").glob("*/record.json")
              if read(p)["unit"]["method"] == "recipient_and_event"]
        rec = read(p)
        req = read(p.with_name("request.json"))
        assert rec["status"]=="OK" and sha(req)==rec["request_sha256"]
        return p, rec["unit"]["root_id"], req
    path,uid,ordinary = first("Writer0")
    _,judge_uid,reference = first("Judge0")
    answer=read(path.with_name("response.json"))["answer"].strip()
    assert uid==judge_uid and reference["messages"][-1]["content"].count(answer)==1
    cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    assert cards[uid]["partition"]=="development" and cards[uid]["domain"]=="PersistBench"
    packet=json.loads(ordinary["messages"][-1]["content"])
    plan=packet.pop("task_expert")
    assert plan["deliverable"] and plan["open_decisions"] and packet["history"] and packet["uses"]
    no_plan=deepcopy(ordinary)
    no_plan["messages"][-1]["content"]=json.dumps(packet,ensure_ascii=False)
    jobs={(uid,"plan"):ordinary,(uid,"no_plan"):no_plan}
    return compare_writers(repo,name,root/"gift_plan_one_root_v1",uid,jobs,reference,answer,dispatch)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(),"--dispatch" in sys.argv),indent=2))
