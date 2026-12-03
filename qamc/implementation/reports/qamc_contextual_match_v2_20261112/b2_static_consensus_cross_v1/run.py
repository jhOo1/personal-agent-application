"""Recover the registered fourth cell, searching first draws before allocating new stages."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path
import sys

PARENT = Path(__file__).resolve().parent.parent / "b2_packet_state_policy_v1"

HERE = Path(__file__).resolve().parent
ARM = "STATIC_CONSENSUS_EMPTY_NATIVE"
if not os.getenv("QAMC_FOURTH_CELL"):
    shell = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    assert shell.read_text().count(marker) == 1 and __debug__
    for k in ("QAMC_CONTROLS_REPLAY","QAMC_GENERATOR_REPLAY","QAMC_GRADE_REPLAY","QAMC_FOURTH_CELL"):
        os.environ[k] = "1"
    os.environ["QAMC_FOURTH_PATH"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", shell.read_text().replace(marker, 'script="$QAMC_FOURTH_PATH"'), str(shell)])

from static_candidate import static_candidate

with redirect_stdout(StringIO()) as check:
    g = run_path(str(PARENT / "verify_grading.py"))
assert json.loads(check.getvalue()) == json.loads((PARENT / "GRADING_REPLAY.json").read_bytes())
from score_deliveries import score_deliveries

s, cards, run = g["s"], g["cards"], g["run"]
service = run["service"]
private = s.ROOT / HERE.name / "private"
os.umask(0o077)
private.mkdir(parents=True,exist_ok=True)
def lock(path, value):
    if path.exists():
        assert s.read(path) == value, path.name
    else:
        from qamc.transport_helpers import atomic_json
        atomic_json(path, value)

registered = {}
def bind(key, path):
    norm = str((s.REPO / path).resolve().relative_to(s.REPO))
    if key in registered:
        assert registered[key] == norm
    registered[key] = norm

for (u,stage), by_hash in run["paths"].items():
    for digest, path in by_hash.items():
        bind((u,stage,digest),path)
for source in (run["parent_bound"],run["bindings"]):
    for key,path in source.items():
        # For static preparation/ordinary writing the static assignment is authoritative.
        registered[key] = str((s.REPO/path).resolve().relative_to(s.REPO))
for (u,stage,field,h),path in g["unique"].items():
    bind((u,stage+"/"+field,h), path)

journal_pin = private / "JOURNAL_INDEX.json"
if not journal_pin.exists():
    lock(journal_pin,[p for p in s.journals() if HERE.name not in Path(p).parts])
journals = s.read(journal_pin)
class NeedReceipt(Exception):
    pass

def collect(wanted):
    def get(u, stage, wire):
        h = s.sha(wire)
        path = registered.get((u,stage,h))
        if path is None:
            wanted[(u,stage,h)] = wire
            raise NeedReceipt()
        return s.receipt(path, wire, service)
    delivered = {}
    for u,c in cards.items():
        try:
            delivered[u,ARM] = static_candidate(c["task"],c["sources"],lambda stage,w:get(u,stage,w))
        except NeedReceipt:
            pass
    return delivered

def restore(wanted, wave):
    by_stage = defaultdict(dict)
    for (u,stage,h),w in wanted.items():
        assert s.sha(w) == h
        by_stage[stage][u,ARM] = w
    pending = []
    for stage,jobs in by_stage.items():
        assigned = private / f"DONORS_{wave}_{s.sha(stage)}.json"
        if not assigned.exists():
            hits,_ = s.archive(jobs, journals, service, cards, stage.split("/")[0])
            lock(assigned, [[u,a,s.sha(w),hits.get((u,a))] for (u,a),w in jobs.items()])
        hits = {}
        membership = set()
        for u,a,h,path in s.read(assigned):
            assert (u,a) not in membership and h == s.sha(jobs[u,a])
            membership.add((u,a))
            if path:
                s.receipt(path,jobs[u,a],service)
                hits[u,a] = path
        assert membership == set(jobs)
        for (u,a),w in jobs.items():
            h = s.sha(w)
            path = hits.get((u,a))
            if path is None:
                pending.append([u,stage,h,w])
            else:
                bind((u,stage,h),path)
    if pending:
        taskfile = private / f"WAVE_{wave}.json"
        lock(taskfile, {"service":service,"pending":pending})
        ledger = private / f"RETURN_{wave}.json"
        if not ledger.exists():
            print(json.dumps({"wave":wave,"available_units":len(wanted)-len(pending),
                              "pending":dict(Counter(i[1] for i in pending))},sort_keys=True))
            return False
        rows = s.read(ledger)
        assert len(rows) == len(pending)
        for (u,stage,h,w),(ru,rs,rh,path) in zip(pending,rows):
            assert (ru,rs,rh) == (u,stage,h)
            s.receipt(path,w,service)
            bind((u,stage,h),path)
    return True

def main():
    for wave in range(1,12):
        wanted = {}
        delivered = collect(wanted)
        if not wanted:
            break
        if not restore(wanted,wave):
            return
    assert len(delivered) == len(cards)
    lock(private / "DELIVERIES.json",[[u,a,delivery] for (u,a),delivery in delivered.items()])
    for wave in range(12,15):
        wanted = {}
        def grade(u,a,stage,field,w):
            h = s.sha(w)
            key = (u,stage+"/"+field,h)
            if key in registered:
                return s.receipt(registered[key],w,service)
            wanted[key] = w
            # Only for collecting independent grading wires. Never aggregate this pass.
            return {"request_sha256":h,"status":"MISSING","answer":None}
        rows = score_deliveries(delivered,cards,g["ctx"],grade,s.ext)
        if not wanted:
            break
        if not restore(wanted,wave):
            return
    assert not wanted
    lock(private / "OUTCOMES.json",list(rows.values()))
    summarize = run_path(str(HERE / "summarize.py"))["summarize"]
    summary = summarize(s,cards,g,rows,delivered)
    print(json.dumps(summary,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
