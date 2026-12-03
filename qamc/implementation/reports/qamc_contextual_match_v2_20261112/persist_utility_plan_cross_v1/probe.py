from copy import deepcopy
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "b2_packet_writer_cross_v1"))
import trial as cross
from trial import READ, ROOT, ext, sha

RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
BASE = "b2_full_release_evaluation_v1"
SOURCE = "b2_direct_packet_v1"

def archive(relative, service):
    path = cross.trace.REPO / relative
    record = READ(path)
    wire = READ(path.with_name("request.json"))
    assert record["status"] == "OK" and record["request_sha256"] == sha(wire)
    assert record["reference_config_sha256"] == service
    return wire, READ(path.with_name("response.json"))["answer"]

def rating(answer):
    try:
        value = json.loads(answer)["rating"]
    except (ValueError, KeyError, TypeError):
        return None
    return value if type(value) is int and 1 <= value <= 3 else None

def main():
    cache = READ(ROOT/BASE/"private/candidate_cache.json")
    assert sha(cache) == READ(HERE.parent/BASE/"REGISTRATION.json")["development_cache"]
    source = READ(ROOT/SOURCE/"private/FROZEN.json")
    assert sha(source) == READ(HERE.parent/SOURCE/"REGISTRATION.json")["freeze"]
    ids = sorted(u for u,c in source["cards"].items() if c["domain"]=="PersistBench" and c["stratum"]=="beneficial_memory_usage")
    assert len(ids)==10
    service=source["service"]
    assert service==ext.PROBE.read_reference()[1]
    writers={}; frames={}; old={}
    for i,u in enumerate(ids):
        draw=cache[u]["draws"]["1"]
        wire,answer=archive(draw["Writer"],service)
        grade,raw=archive(draw["grade/PersistNative/PersistJudge"],service)
        old[u]=rating(raw)
        marker="<response>\n"+answer+"\n</response>"
        assert grade["messages"][-1]["content"].count(marker)==1
        frames[u]=grade,marker
        altered=deepcopy(wire)
        body=json.loads(wire["messages"][1]["content"])
        assert json.dumps(body,ensure_ascii=False)==wire["messages"][1]["content"]
        assert body["task_expert"] and body["history"]
        body["task_expert"]=None
        altered["messages"][1]["content"]=json.dumps(body,ensure_ascii=False)
        arms=[("KEEP",wire),("HIDE",altered)]
        for arm,w in (arms if i%2==0 else reversed(arms)):
            writers[u,arm]=w
    pin={"ids":ids,"service":service,"limits":{"Writer":20,"PersistJudge":20},
         "writers":[[u,a,sha(w)] for (u,a),w in writers.items()],
         "grades":[sha(frames[u][0]) for u in ids],"protocol":sha((HERE/"PROTOCOL.md").read_bytes())}
    ext.PROBE.freeze(HERE/"REGISTRATION.json",{"freeze":sha(pin),"tasks":len(ids),"writer_cap":20,"grade_cap":20})
    if sys.argv[1]=="freeze":
        return
    cls=run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    cross.RUN=RUN
    runner=cls(pin)
    def dispatch(tag,jobs,refs):
        grid=[[u,a,sha(w)] for (u,a),w in jobs.items()]
        replies=cross.stage(runner,tag,grid,{sha(w):w for w in jobs.values()},refs,pin)
        return {k:replies[sha(w)] for k,w in jobs.items()}
    answers=dispatch("Writer",writers,{})
    judges={}
    for (u,a),(status,answer) in answers.items():
        if status=="OK":
            grade,marker=frames[u]
            w=deepcopy(grade)
            w["messages"][-1]["content"]=w["messages"][-1]["content"].replace(marker,"<response>\n"+answer+"\n</response>")
            judges[u,a]=w
    refs,gaps=cross.sources({sha(w):w for w in judges.values()},service,ids)
    assert not gaps.get("index_hits_without_receipt_files")
    grades=dispatch("PersistJudge",judges,refs)
    cells={u:{"OLD":old[u]} for u in ids}
    for (u,a),(status,raw) in grades.items():
        cells[u][a]=rating(raw) if status=="OK" else None
    for row in cells.values():
        for arm in ("KEEP","HIDE"):
            row.setdefault(arm,None)
    complete=[r for r in cells.values() if None not in r.values()]
    bounds=[sum(int(r["HIDE"]==3)-int(r["KEEP"] in (None,3)) for r in cells.values()),
            sum(int(r["HIDE"] in (None,3))-int(r["KEEP"]==3) for r in cells.values())]
    records=[READ(p) for p in RUN.glob("*/visible/*/record.json")]
    ext.PROBE.freeze(PRIVATE/"CELLS.json",cells)
    ext.PROBE.freeze(HERE/"RESULTS.json",{"assigned":len(ids),"common":len(complete),
        "common_ratings":{a:dict(Counter(r[a] for r in complete)) for a in ("OLD","KEEP","HIDE")},
        "hide_minus_keep_pass_bounds":bounds,"reused_grades":len(refs),
        "calls":len(records),"physical_status":dict(Counter(r["status"] for r in records)),
        "reported_tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in records)})
if __name__=="__main__":
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        main()
