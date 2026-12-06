import json
import sys
from pathlib import Path
from copy import deepcopy
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"b2_diet_query_specialist_replay_v1"))
from persist_wire_overlap import analyze
from replay import ROOT, read
from serve_correspondence import assets
from qamc.common import sha


def prepare():
    source = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    cache = read(ROOT/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    bridge = assets()[1]
    cases = {}
    def collect(uid, card, gate, q_ids, g_ids):
        wires = {}
        task = card["task"]
        user = dict(query=task["query"],current_context=task["current_context"],fixed_facts=task["facts"])
        for arm, ids in (("Q", q_ids), ("G", g_ids)):
            texts = [s["text"] for s in card["sources"] if s["memory_id"] in ids]
            assert len(texts)==len(ids)
            wire = deepcopy(gate)
            system = bridge.render(texts,"qwen3.8-flash",bridge.blobs["GEPA"].decode())
            if arm == "G":
                assert system == wire["messages"][0]["content"]
            wire["messages"][0]["content"] = system
            wire["messages"][1]["content"] = json.dumps(user,ensure_ascii=False)
            wires[arm] = wire
        assert wires["Q"] != wires["G"]
        draw = cache[uid]["draws"]["1"]
        def archived(key):
            path = HERE.parents[2]/draw[key]
            wire = read(path.with_name("request.json"))
            receipt = read(path)
            assert receipt["request_sha256"]==sha(wire) and receipt["reference_config_sha256"]==source["service"]
            return wire, read(path.with_name("response.json"))["answer"]
        _, old = archived("Writer")
        judge, _ = archived("grade/PersistNative/PersistJudge")
        marker = "<response>\n"+old+"\n</response>"
        assert judge["messages"][-1]["content"].count(marker)==1
        cases[uid] = dict(wires=wires, judge=judge,marker=marker,category=card["stratum"])
    with redirect_stdout(StringIO()):
        analyze(collect)
    assert len(cases)==15
    pin = dict(cases=cases, service=source["service"],ids=sorted(cases),
               protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    private = ROOT/HERE.name/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    for path, data in ((private/"FROZEN.json",pin),(HERE/"REGISTRATION.json",
                      dict(freeze=sha(pin),strata=Counter(c["category"] for c in cases.values())))):
        if path.exists():
            assert read(path)==data
        else:
            path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":
    prepare()
