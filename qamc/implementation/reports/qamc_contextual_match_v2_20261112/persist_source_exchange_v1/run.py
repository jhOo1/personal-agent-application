from copy import deepcopy
from pathlib import Path
from runpy import run_path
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
        dispatch(f"Judge{i}",judges)
    from settle import settle
    ext.PROBE.freeze(HERE/"RESULTS_NATIVE.json",settle(RUN))

if __name__=="__main__":
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        run()
