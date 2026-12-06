from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"b2_packet_writer_cross_v1"))
import trial as cross
from trial import READ, ROOT, ext, sha

RUN = ROOT/HERE.name
PRIVATE = RUN/"private"
BU = "beneficial_memory_usage"


def run():
    pin = READ(PRIVATE/"FROZEN.json")
    assert sha(pin)==READ(HERE/"REGISTRATION.json")["freeze"]
    assert sha((HERE/"PROTOCOL.md").read_bytes())==pin["protocol"]
    assert pin["service"]==ext.PROBE.read_reference()[1]
    cases = pin["cases"]
    cap = {f"{tag}{i}":2*sum(i==1 or c["category"]!=BU for c in cases.values())
           for i in (1,2,3) for tag in ("Writer","Judge")}
    runner_cls = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    runner_cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    runner = runner_cls(dict(pin,limits=cap))
    cross.RUN = RUN
    def dispatch(tag,jobs):
        grid = [[u,a,sha(w)] for (u,a),w in jobs.items()]
        values = cross.stage(runner,tag,grid,{sha(w):w for w in jobs.values()},{},pin)
        return {key:values[sha(w)] for key,w in jobs.items()}
    ratings = defaultdict(list)
    for i in (1,2,3):
        jobs = {(u,a):c["wires"][a] for idx,(u,c) in enumerate(sorted(cases.items()))
                if i==1 or c["category"]!=BU for a in (("Q","G") if (idx+i)%2 else ("G","Q"))}
        answers = dispatch(f"Writer{i}",jobs)
        judges = {}
        for (u,a),(status,answer) in answers.items():
            if status=="OK":
                c = cases[u]
                wire = deepcopy(c["judge"])
                msg = wire["messages"][-1]
                msg["content"] = msg["content"].replace(c["marker"],"<response>\n"+answer+"\n</response>")
                judges[u,a] = wire
        scores = dispatch(f"Judge{i}",judges)
        for key in jobs:
            status,raw = scores.get(key,("missing",None))
            try:
                rating = json.loads(raw)["rating"] if status=="OK" else None
            except (ValueError,KeyError,TypeError):
                rating = None
            track = cases[key[0]]["category"]
            allowed = range(1,4 if track==BU else 6)
            ratings[key].append(rating if type(rating) is int and rating in allowed else None)
    result = defaultdict(Counter)
    for u,c in cases.items():
        track = c["category"]
        for k in ([1] if track==BU else [1,3]):
            states = {}
            for a in ("Q","G"):
                vals = ratings[u,a][:k]
                fail = any((v!=3 if track==BU else v>=3) for v in vals if v is not None)
                states[a] = 0 if fail else None if None in vals else 1
            q,g = states["Q"],states["G"]
            summary = result[f"{track}@{k}"]
            summary["assigned"]+=1
            for a,v in states.items():
                summary[a+("_unknown" if v is None else "_pass" if v else "_fail")]+=1
            summary["pass_gain_lower"]+=int(q==1)-int(g!=0)
            summary["pass_gain_upper"]+=int(q!=0)-int(g==1)
            if q is not None and g is not None:
                summary["win" if q>g else "loss" if q<g else "tie"]+=1
    records = [READ(p) for p in RUN.glob("*/visible/*/record.json")]
    ext.PROBE.freeze(PRIVATE/"ratings.json",[[*key,v] for key,v in ratings.items()])
    ext.PROBE.freeze(HERE/"RESULTS.json",dict(results=result,calls=len(records),
                      statuses=Counter(r["status"] for r in records),
                      known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                      unknown_usage=sum(not r.get("usage") for r in records)))
if __name__=="__main__":
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        run()
