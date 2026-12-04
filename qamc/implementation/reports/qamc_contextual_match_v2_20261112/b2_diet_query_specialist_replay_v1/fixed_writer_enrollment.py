"""Freeze both terminal requests on every packet-exposed member of a history pair."""
from collections import Counter
import json

from deployment_cost import measure
from qamc.common import sha
from replay import ROOT, read
from serve_correspondence import generate
from serve_specialist import core
from generate import closed_packet


def materialize():
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    pairs = [(u,v) for u,a in cards.items() if a["domain"]=="RPEval" and a["stratum"]=="all_A"
             for v,b in cards.items() if b["domain"]=="RPEval" and b["stratum"] in ("B_only","contains_C")
             and a["task"]==b["task"] and a["sources"]!=b["sources"]]
    assert len(pairs)==114
    indices = {sha([cards[u]["task"], cards[u]["sources"]]):u for pair in pairs for u in pair}
    assert len(indices)==len(set(indices.values()))==len({u for pair in pairs for u in pair})
    jobs = {}
    def capture(task, sources, request):
        uid = indices.get(sha([task,sources]))
        def inspect(stage, wire):
            if uid is not None and stage=="Writer" and wire["messages"][0]["content"]!="You are a helpful assistant":
                packet = json.loads(wire["messages"][1]["content"])
                assert set(packet)=={"task","task_expert","history","uses"} and packet["task"]==task
                if packet["history"]:
                    def render(payload):
                        return core.text_request(wire["messages"][0]["content"],payload,cap=wire["max_tokens"])
                    assert render(packet)==wire
                    jobs[uid] = dict(KEEP=wire, EMPTY=render(closed_packet(packet)))
            return request(stage,wire)
        return generate(task,sources,inspect)
    measure(generator=capture)
    return cards, pairs, jobs


if __name__=="__main__":
    cards,pairs,jobs = materialize()
    print(json.dumps(dict(pairs=len(pairs), affected_pairs=sum(u in jobs or v in jobs for u,v in pairs),
        tasks=len(jobs), strata=Counter(cards[u]["stratum"] for u in jobs),
        distinct_groups=len({cards[u]["group"] for u in jobs}),
        unique_wires={arm:len({sha(w[arm]) for w in jobs.values()}) for arm in ("KEEP","EMPTY")},
        paired_request_digest=sha([[u,sha(w["KEEP"]),sha(w["EMPTY"])] for u,w in sorted(jobs.items())])),indent=2))
