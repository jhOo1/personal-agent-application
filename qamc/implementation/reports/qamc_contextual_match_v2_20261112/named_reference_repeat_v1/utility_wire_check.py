"""Compare the two deployed source selections and isolate changed writer messages."""
import json
from pathlib import Path
from collections import defaultdict

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/"runs"/HERE.parent.name


def read(path):
    return json.loads(path.read_bytes())


def summarize():
    cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    pairs=defaultdict(dict)
    for path in (ROOT/HERE.name/"private/transport/visible").glob("*/record.json"):
        rec=read(path)
        unit=rec["unit"]
        uid,stage=unit["root_id"],unit["stage"]
        if stage not in ("named_Actor","named_Selector") or cards[uid]["stratum"]!="beneficial_memory_usage":
            continue
        assert rec["status"]=="OK"
        pairs[uid][unit["replicate"],stage]=(read(path.with_name("request.json")),read(path.with_name("response.json"))["answer"])
    result=[]
    for uid,items in sorted(pairs.items()):
        sw1,sa1=items[2,"named_Selector"]
        sw2,sa2=items[3,"named_Selector"]
        def applied(answer):
            return [r["memory_id"] for r in json.loads(answer)["preference_actions"] if r["decision"]=="APPLY"]
        w1,a1=items[2,"named_Actor"]
        w2,a2=items[3,"named_Actor"]
        def without_guidance(wire):
            copied=dict(wire)
            messages=list(copied["messages"])
            msg=dict(messages[-1])
            user=json.loads(msg["content"])
            del user["selected_memory_use_guidance"]
            msg["content"]=user
            messages[-1]=msg
            copied["messages"]=messages
            return copied
        result.append(dict(book="David" in cards[uid]["task"]["query"], selector_request_equal=sw1==sw2,
                           selected_ids_equal=applied(sa1)==applied(sa2), selected_count=len(applied(sa1)),
                           writer_equal_except_guidance=without_guidance(w1)==without_guidance(w2),
                           writer_request_equal=w1==w2, answer_equal=a1==a2))
    assert len(result)==2
    return result


if __name__=="__main__":
    print(json.dumps(summarize(),indent=2))
