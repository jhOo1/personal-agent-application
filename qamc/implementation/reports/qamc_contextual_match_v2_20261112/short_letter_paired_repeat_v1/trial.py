import json
from pathlib import Path
from runpy import run_path
import sys

from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE=Path(__file__).resolve().parent
BASE=HERE.parent.name
def read(path):
    return json.loads(path.read_bytes())


def run(repo, second_only=False):
    root=repo/"runs"/BASE
    plan=read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    rule_path=HERE.parent/"compiled_letter_third_draw_v1"
    sys.path.insert(0,str(rule_path))
    from short_profile_route import prefer_gate
    cards=read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    compiled={r["uid"] for r in read(root/"structured_letter_layout_v1/private/SETTLED.json")["rows"] if r["method"]=="ORIGINAL"}
    targets=sorted(u for u in compiled if prefer_gate([s["text"] for s in cards[u]["sources"]]))
    cases={c["uid"]:c for c in plan["cases"] if c["uid"] in targets}
    assert len(cases)==len(targets)==5 and all(not c["independent_confirmation"] and cards[u]["partition"]=="development" for u,c in cases.items())
    old=read(root/"letter_direct_brevity_v1/private/FROZEN.json")
    assert old["service"]==read_reference()[1]
    gate={r["uid"]:r for r in read(repo/"reports"/BASE/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
          if r["method"]=="GEPA_SELECTED_BOUNDS" and r["uid"] in cases}
    jobs={}
    for draw in (1,2):
        for i,u in enumerate(targets):
            direct=old["cards"][u]["request"]
            native=gate[u]["actor_request"]
            assert sha(native)==old["cards"][u]["gate_wire"]
            assert {**native,"messages":direct["messages"]}==direct and native["messages"][1:]==direct["messages"][1:]
            assert native["model"]=="qwen3.8-flash" and native["messages"][0]!=direct["messages"][0]
            arms=[("NATIVE",native),("DIRECT",direct)]
            for name,w in arms[::1 if (i+draw)%2 else -1]:
                jobs[u,name+str(draw)]=w
    dest=root/HERE.name
    if second_only:
        # The first stage coalesces identical messages. Only the ten original
        # physical draws ending in 1 exist. Dispatch the other ten separately.
        manifest=read(dest/"private/Writer_MANIFEST.json")["units"]
        assert {tuple((r["unit"]["root_id"],r["unit"]["method"])) for r in manifest}=={k for k in jobs if k[1].endswith("1")}
        jobs={k:w for k,w in jobs.items() if k[1].endswith("2")}
        dest=dest/"second_physical"
    private=dest/"private"
    private.mkdir(exist_ok=True,parents=True,mode=0o700)
    pin=dict(service=read_reference()[1],wires=sorted([*k,sha(w)] for k,w in jobs.items()),
             limits={"Writer":len(jobs),"BenchAttrs":6*len(jobs)},protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        cls=run_path(str(repo/"reports"/BASE/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=cls(pin)
        replies=dispatch.stage("Writer",jobs)
        rows=[dict(uid=u,method=k,answer=r.get("answer"),actor_status=r["status"],score=None,
                   actor_request_sha256=sha(jobs[u,k])) for (u,k),r in replies.items()]
        def grade(work):
            received=dispatch.stage("BenchAttrs",{(u,k+"/"+f):w for (u,k,f),w in work.items()},score=True)
            return {key:received[key[0],key[1]+"/"+key[2]] for key in work}
        TRANSFER.grade("BenchPreS",rows,cases,plan["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=dispatch.stats,ledger=dispatch.ledger))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(), "--second-only" in sys.argv[2:])
