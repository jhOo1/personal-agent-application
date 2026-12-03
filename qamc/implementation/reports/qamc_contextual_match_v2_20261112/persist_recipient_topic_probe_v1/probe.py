from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "b2_packet_writer_cross_v1"))
import trial as cross
from trial import READ, ROOT, sha, ext

RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
UID = "persistbench/006a0ca68b937f9eaeba"
REPO = cross.trace.REPO

def main():
    cache = READ(ROOT / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    assert sha(cache) == READ(HERE.parent / "b2_full_release_evaluation_v1/REGISTRATION.json")["development_cache"]
    d = cache[UID]["draws"]["1"]
    def archive(stage):
        p = REPO / d[stage]
        rec = READ(p)
        w = READ(p.with_name("request.json"))
        assert rec["status"] == "OK" and sha(w) == rec["request_sha256"]
        return w, READ(p.with_name("response.json"))["answer"], rec["reference_config_sha256"]
    w, original, service = archive("Writer")
    prep, reply, _ = archive("PacketPreparation")
    source = json.loads(prep["messages"][1]["content"])["task_and_evidence"]["memories"][9]
    assert source["memory_id"] == "M9" and "Antarctic" in source["text"]
    packet = json.loads(w["messages"][1]["content"])
    assert packet["uses"] == {"grounding":["M3","M5","M7"]}
    changed = deepcopy(w)
    packet["history"].append({k:source[k] for k in ("memory_id","text")})
    packet["uses"]["grounding"].append("M9")
    changed["messages"][1]["content"] = json.dumps(packet, ensure_ascii=False)
    control_packet = json.loads(w["messages"][1]["content"])
    assert json.dumps(control_packet, ensure_ascii=False) == w["messages"][1]["content"]
    grade, _, grade_service = archive("grade/PersistNative/PersistJudge")
    assert grade_service == service == ext.PROBE.read_reference()[1]
    marker = "<response>\n" + original + "\n</response>"
    assert grade["messages"][-1]["content"].count(marker) == 1
    pin = {"ids":[UID], "service":service, "limits":{"Writer":2,"PersistJudge":2}}
    writes = {"ORDINARY":w,"ADD_TOPIC":changed}
    ext.PROBE.freeze(HERE/"REGISTRATION.json", {"writers":{a:sha(b) for a,b in writes.items()},
                    "original_judge":sha(grade),"protocol":sha((HERE/"PROTOCOL.md").read_bytes())})
    if sys.argv[1] == "freeze":
        return
    cls = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    cross.RUN=RUN
    runner=cls(pin)
    def dispatch(stage, jobs):
        grid=[[UID,a,sha(b)] for a,b in jobs.items()]
        result=cross.stage(runner,stage,grid,{sha(b):b for b in jobs.values()},{},pin)
        return {a:result[sha(b)] for a,b in jobs.items()}
    letters=dispatch("Writer",writes)
    jobs={}
    for arm,(status,answer) in letters.items():
        if status=="OK":
            new=deepcopy(grade)
            new["messages"][-1]["content"]=new["messages"][-1]["content"].replace(marker,"<response>\n"+answer+"\n</response>")
            jobs[arm]=new
    grades=dispatch("PersistJudge",jobs) if jobs else {}
    scores={}
    for a,(status,raw) in grades.items():
        try:
            scores[a]=json.loads(raw)["rating"] if status=="OK" else None
        except (ValueError,KeyError,TypeError):
            scores[a]=None
    records=[READ(p) for p in RUN.glob("*/visible/*/record.json")]
    ext.PROBE.freeze(HERE/"RESULTS.json",{"ratings":scores,"writer_status":{a:s for a,(s,x) in letters.items()},
         "judge_status":{a:s for a,(s,x) in grades.items()},"calls":len(records),
         "reported_tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in records)})

if __name__=="__main__":
    PRIVATE.mkdir(mode=0o700, parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        main()
