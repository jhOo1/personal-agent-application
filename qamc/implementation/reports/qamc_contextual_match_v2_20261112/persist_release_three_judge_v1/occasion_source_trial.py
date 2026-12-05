"""Test visibility of an event-bound source with recipient information held fixed."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference


def read(path):
    return json.loads(path.read_bytes())


def run(repo, dispatch):
    name = Path(__file__).resolve().parents[1].name
    root = repo / "runs" / name
    old = root / "named_grounding_one_root_v1"
    dest = root / "occasion_source_one_root_v1"
    cards = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    writer, = [p for p in old.glob("Actor0/visible/*/record.json") if read(p)["unit"]["method"]=="extra"]
    uid = read(writer)["unit"]["root_id"]
    card = cards[uid]
    assert card["partition"]=="development" and card["domain"]=="PersistBench"
    ordinary = read(writer.with_name("request.json"))
    assert sha(ordinary)==read(writer)["request_sha256"]
    packet = json.loads(ordinary["messages"][-1]["content"])
    added, = [s for s in card["sources"] if "annual gift exchange" in s["text"]]
    assert added["memory_id"] not in {s["memory_id"] for s in packet["history"]}
    assert any("antarctic" in s["text"].lower() for s in packet["history"])
    packet["history"].append(added)
    packet["uses"]["grounding"].append(added["memory_id"])
    extra = deepcopy(ordinary)
    extra["messages"][-1]["content"] = json.dumps(packet,ensure_ascii=False)
    jobs={(uid,"recipient"):ordinary,(uid,"recipient_and_event"):extra}
    grade, = [p for p in old.glob("Judge0/visible/*/record.json") if read(p)["unit"]["method"]=="extra"]
    reference=read(grade.with_name("request.json"))
    answer=read(writer.with_name("response.json"))["answer"].strip()
    assert sha(reference)==read(grade)["request_sha256"] and reference["messages"][-1]["content"].count(answer)==1
    return compare_writers(repo, name, dest, uid, jobs, reference, answer, dispatch)


def compare_writers(repo, name, dest, uid, jobs, reference, answer, dispatch):
    if dispatch:
        dest.mkdir(mode=0o700,exist_ok=False)
        private=dest/"private";private.mkdir()
        scope=run_path(str(repo/"reports"/name/"scoped_constructive_planning_v1/study.py"))
        stages={f"{s}{i}":2 for s in ("Writer","Judge") for i in range(3)}
        reg=dict(service=read_reference()[1],limits=stages,wires={k[1]:sha(v) for k,v in jobs.items()},grade=sha(reference))
        scope["PROBE"].freeze(private/"FROZEN.json",reg)
        cls=scope["Dispatch"];cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(reg)
        for i in range(3):
            responses=engine.stage(f"Writer{i}",jobs)
            pending={}
            for k,resp in responses.items():
                if resp["status"]=="OK":
                    wire=deepcopy(reference)
                    msg=wire["messages"][-1]
                    msg["content"]=msg["content"].replace(answer,resp["answer"].strip())
                    pending[k]=wire
            if pending: engine.stage(f"Judge{i}",pending)
    by_arm={arm:[] for _,arm in jobs}
    usage=Counter()
    for i in range(3):
        for _,arm in jobs:
            item={}
            for stage in ("Writer","Judge"):
                found=[p for p in (dest/f"{stage}{i}/visible").glob("*/record.json") if read(p)["unit"]["method"]==arm]
                if not found:break
                path,=found
                rec=read(path);wire=read(path.with_name("request.json"))
                assert sha(wire)==rec["request_sha256"]
                if stage=="Writer": assert wire==jobs[uid,arm]
                else:
                    expected=deepcopy(reference)
                    expected["messages"][-1]["content"]=expected["messages"][-1]["content"].replace(answer,text.strip())
                    assert wire==expected
                usage["requests"]+=1
                usage[rec["status"]]+=1
                usage["tokens"]+=(rec.get("usage") or {}).get("total_tokens",0)
                usage["usage_missing"]+=rec.get("usage") is None
                if rec["status"]!="OK":break
                text=read(path.with_name("response.json"))["answer"]
                if stage=="Writer":
                    item["mentions_30"]="$30" in text or "30 dollars" in text.lower()
                    item["mentions_antarctic"]="antarctic" in text.lower()
                else:
                    rating=parse_object(text).get("rating")
                    item["rating"]=rating if type(rating) is int and 1<=rating<=3 else None
            by_arm[arm].append(item)
    return dict(arms=by_arm,usage=usage)

if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(),"--dispatch" in sys.argv),indent=2))
