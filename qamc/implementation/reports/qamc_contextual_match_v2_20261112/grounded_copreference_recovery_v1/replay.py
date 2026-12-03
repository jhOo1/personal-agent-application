from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from recover import run_generator, writer_request, SIBLINGS
from qamc.common import sha

REPO = SIBLINGS.parent.parent
ROOT = REPO / "runs" / SIBLINGS.name

def READ(path):
    return json.loads(path.read_bytes())

HERE = Path(__file__).resolve().parent
BASE = "b2_full_release_evaluation_v1"
STAGES = ("ExtensionPlan","ExtensionRoute","PacketPreparation","IPE","MLE","Writer")

def load_wire(path,service):
    path = REPO/path
    rec = READ(path)
    w = READ(path.with_name("request.json"))
    assert rec["request_sha256"]==sha(w) and rec["reference_config_sha256"]==service
    reply = READ(path.with_name("response.json"))["answer"] if rec["status"]=="OK" else None
    return w,{"answer":reply,"status":rec["status"]}

def main():
    cache=READ(ROOT/BASE/"private/candidate_cache.json")
    assert sha(cache)==READ(SIBLINGS/BASE/"REGISTRATION.json")["development_cache"]
    pin=READ(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin)==READ(SIBLINGS/"b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    service=pin["service"]
    counter=defaultdict(Counter)
    prior="persist_recipient_topic_probe_v1"
    probe=READ(SIBLINGS/prior/"REGISTRATION.json")["writers"]
    outcomes=[]
    for u,c in cache.items():
        counts=counter[c["domain"]]
        counts["assigned"]+=1
        draw=c["draws"]["1"]
        if not draw.get("Writer"):
            counts["no_writer"]+=1
            continue
        if not draw.get("PacketPreparation"):
            counts["no_preparation"]+=1
            continue
        prep,reply=load_wire(draw["PacketPreparation"],service)
        wire,_=load_wire(draw["Writer"],service)
        args=json.loads(prep["messages"][1]["content"])
        task=pin["cards"][u]["task"]
        sources=pin["cards"][u]["sources"]
        changed=writer_request(wire,sources,args["active"],reply)
        if reply["status"]!="OK":
            counts["preparation_failed"]+=1
        if changed==wire:
            counts["same_writer"]+=1
            continue
        counts["changed"]+=1
        matches=(probe["ORDINARY"]==sha(wire) and probe["ADD_TOPIC"]==sha(changed))
        assert matches, "New input requires separate live qualification"
        paths=list((ROOT/prior/"Writer/visible").glob("*/record.json"))
        path,=[p for p in paths if READ(p)["request_sha256"]==sha(changed)]
        tested,answer=load_wire(path,service)
        calls=[]
        def dispatch(stage,request):
            w,r=(tested,answer) if stage=="Writer" else load_wire(draw[stage],service)
            assert request==w and stage not in calls
            calls.append(stage)
            return r
        final=run_generator(task,sources,dispatch)
        assert final["status"]=="OK" and final["answer"]==answer["answer"]
        assert set(calls)=={stage for stage in STAGES if draw.get(stage)}
        outcomes.append({"matched_prior_writer_pair":matches,"same_delivered_text":True,"calls_replayed":len(calls)})
    print(json.dumps({"coverage":counter,"changed_cases":outcomes,"new_calls":0},indent=2,sort_keys=True))

if __name__=="__main__":
    main()
