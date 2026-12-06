"""Verify the exact transmitted messages, receipt ownership and stored ratings."""
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys


def read(p):
    return json.loads(p.read_text())


def verify(directory):
    pin = read(directory/"private/FROZEN.json")
    ratings = {(u,a):vs for u,a,vs in read(directory/"private/ratings_native.json")}
    trace = {}
    costs = Counter()
    for path in directory.glob("*/visible/*/record.json"):
        rec = read(path)
        tag = path.parents[2].name
        assert rec["unit"]["stage"] == tag
        key = (rec["unit"]["root_id"],rec["unit"]["method"],tag)
        assert key not in trace and not rec["automatic_retries"]
        assert rec["reference_config_sha256"] == pin["service"]
        wire = read(path.with_name("request.json"))
        assert wire["model"]=="qwen3.8-flash"
        trace[key] = rec, wire, path
    for uid,c in pin["cases"].items():
        assert c["wires"]["Q"]["messages"][1:] == c["wires"]["G"]["messages"][1:]
        assert c["wires"]["Q"]["messages"][0] != c["wires"]["G"]["messages"][0]
        assert all(c["wires"]["Q"][k]==c["wires"]["G"][k] for k in c["wires"]["G"] if k!="messages")
        for a in ("Q","G"):
            assert len(ratings[uid,a]) == (1 if c["category"]=="beneficial_memory_usage" else 3)
            for i,value in enumerate(ratings[uid,a],start=1):
                rec, wire, path = trace.pop((uid,a,f"Writer{i}"))
                assert wire==c["wires"][a]
                costs["writers"]+=1
                if rec["status"]!="OK":
                    assert value is None
                    continue
                ans = read(path.with_name("response.json"))["answer"]
                r,j,p = trace.pop((uid,a,f"Judge{i}"))
                expected = deepcopy(c["judge"])
                msg = expected["messages"][-1]
                msg["content"] = msg["content"].replace(c["marker"],"<response>\n"+ans+"\n</response>")
                assert expected==j
                costs["judges"]+=1
                if r["status"]=="OK" and value is not None:
                    assert json.loads(read(p.with_name("response.json"))["answer"])["rating" if c["category"]=="beneficial_memory_usage" else "score"]==value
    assert not trace
    return costs


if __name__=="__main__":
    print(json.dumps(verify(Path(sys.argv[1])),indent=2,sort_keys=True))
