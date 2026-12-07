"""Sample the frozen compiled writer at temperature one on each exposed eligible letter."""
from pathlib import Path
import json
import sys
import sqlite3
from runpy import run_path

from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK
from correspondence_compiler import compile_wire
from serve_correspondence import correspondence

def read(path):
    return json.loads(path.read_bytes())

here = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()
draw = int(sys.argv[2])
assert draw in range(3)
root = repo/"runs"/here.parent.name
reference = read(root/"selectivity_withdrawal_v1/private/Writer_MANIFEST.json")["units"]
cards = read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
plan = read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
assert sha(plan)==read(here.parent/"benchpres_repeat_matched_v1/PREFLIGHT.json")["plan_sha256"]
cases={c["uid"]:c for c in plan["cases"] if not c["independent_confirmation"]}
service=read_reference()[1]
assert service==read(root/"structured_letter_layout_v1/private/FROZEN.json")["service"]
original={m["unit"]["root_id"]:m["request"] for m in read(root/"structured_letter_layout_v1/private/Writer_MANIFEST.json")["units"] if m["unit"]["method"]=="ORIGINAL"}
jobs={}
for item in reference:
    uid=item["unit"]["root_id"]
    if item["unit"]["method"]!="FULL":
        continue
    c=cards[uid]
    assert c["domain"]=="BenchPreS" and c["partition"]=="development" and uid in cases
    w=compile_wire(c["task"]["query"],[s["text"] for s in c["sources"]],item["request"],correspondence=correspondence)
    if w is not None:
        assert w==original[uid]
        jobs[uid,"COMPILED"]=dict(w,temperature=1.0)
assert len(jobs)==18
# Check exposed writer archives that exercised this route and the pre-existing temperature-one waves.
dbs=[root/name/"Writer/samples.sqlite" for name in ("selectivity_withdrawal_v1","structured_letter_layout_v1",
     "compiled_letter_third_draw_v1","compiled_letter_emphasis_v1","selectivity_name_only_control_v1")]
dbs.extend((root/"benchpres_repeat_matched_v1").glob("wave-*/generation/execution/samples.sqlite"))
by_hash={sha(w):k for k,w in jobs.items()}
origins={k:{} for k in jobs}
for path in dbs:
    if not path.is_file():
        continue
    with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as db:
        for digest,key in db.execute("select request_sha,unit_key from samples where request_sha in (select value from json_each(?))",(json.dumps(list(by_hash)),)):
            k=by_hash[digest]
            p=path.parent/"visible"/key/"record.json"
            if not p.exists(): continue
            r=read(p)
            if r["unit"]["root_id"]==k[0] and r["reference_config_sha256"]==service:
                assert read(p.with_name("request.json"))==jobs[k]
                origins[k][r["started_unix"]]=p
reuse={}
for k,seen in origins.items():
    matches=sorted(seen.items())
    if len(matches)>draw:
        _,path=matches[draw]
        r=read(path)
        reuse[k]=dict(status=r["status"],answer=read(path.with_name("response.json"))["answer"] if r["status"]=="OK" else None)
dest=root/here.name/f"draw-{draw}"
private=dest/"private"
private.mkdir(exist_ok=True,parents=True,mode=0o700)
pin=dict(service=service,draw=draw,wires=sorted([*k,sha(v)] for k,v in jobs.items()),reuse=sorted(reuse),
         limits=dict(Writer=18,BenchAttrs=108),protocol=sha((here/"PROTOCOL.md").read_bytes()))
probe=RANK["PROBE"]
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        engine=run_path(str(repo/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        engine.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=engine(pin)
        fresh={k:v for k,v in jobs.items() if k not in reuse}
        replies=reuse | (dispatch.stage("Writer",fresh) if fresh else {})
        rows=[dict(uid=u,method=m,answer=r.get("answer"),actor_status=r["status"],score=None,
                   actor_request_sha256=sha(jobs[u,m])) for (u,m),r in replies.items()]
        def grade(work):
            received=dispatch.stage("BenchAttrs",{(u,m+"/"+f):w for (u,m,f),w in work.items()})
            return {key:received[key[0],key[1]+"/"+key[2]] for key in work}
        TRANSFER.grade("BenchPreS",[r for r in rows if r["actor_status"]=="OK"],cases,plan["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=dispatch.stats,ledger=dispatch.ledger))
