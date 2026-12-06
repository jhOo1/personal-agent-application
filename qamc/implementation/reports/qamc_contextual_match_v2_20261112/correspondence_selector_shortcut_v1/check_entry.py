"""Qualify optional serving input against the archived 31-letter dev payloads."""
from collections import Counter
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"b2_diet_query_specialist_replay_v1"))
from serve_compiled_letter import GUIDANCE, MARKER, compiled_request, generate_compiled


def verify(repo):
    root=repo/"runs"/Path(__file__).resolve().parent.parent.name
    read=lambda p:json.loads(p.read_bytes())
    cards=read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    wires={(j["unit"]["root_id"],j["unit"]["method"]):j["request"] for j in
           read(root/"selectivity_withdrawal_v1/private/Writer_MANIFEST.json")["units"]}
    counts=Counter()
    for (uid,arm),wire in wires.items():
        if arm!="FULL":
            continue
        card=cards[uid]
        assert card["partition"]=="development" and card["domain"]=="BenchPreS"
        task,sources=card["task"],card["sources"]
        suffix="\n\n"+task["query"].replace(MARKER,GUIDANCE+MARKER,1)
        content=wire["messages"][0]["content"]
        assert content.endswith(suffix)
        profile=content[:-len(suffix)]
        proposed=compiled_request(task,sources,profile)
        if proposed is None:
            counts["delegated"]+=1
            continue
        assert proposed==wires[uid,"WITHDRAW"]
        calls=[]
        def callback(stage,payload):
            calls.append((stage,payload))
            return {"status":"OK","answer":"Recorded"}
        assert generate_compiled(task,sources,callback,profile)["answer"]=="Recorded"
        assert calls==[("Actor",proposed)]
        assert compiled_request(task,sources,None) is None
        assert compiled_request(task,sources,profile+"\nExtra fact.") is None
        counts["one_call_exact"]+=1
    assert sum(counts.values())==31
    return counts


if __name__=="__main__":
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))
