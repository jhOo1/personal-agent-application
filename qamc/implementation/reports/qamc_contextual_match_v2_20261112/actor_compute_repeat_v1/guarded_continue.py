"""Two exactly unissued Actor cells from a stopped frozen repeat."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3

import qualify as q
import repeat as original
from guarded_transport import CONNECT_OR_READ_TIMEOUT, GuardedSampler, FAILURES_TO_STOP
from transport_inventory import inventory, get_plan, request_sha

HERE = Path(__file__).resolve().parent
RUN = original.RUN.with_name(original.RUN.name + "_unissued")
PRIVATE = RUN / "private"
STAGE = "WithheldDogMax"


def prepare():
    plan = get_plan(original.RUN)
    assert plan == original.prepare()
    settled = q.read(original.PRIVATE / "ACTORS.json")
    previous, _ = inventory(plan, original.RUN)
    assert previous == q.read(HERE / "TRANSPORT.json")
    omitted = [r for r in settled if r["status"] == "UNISSUED"]
    assert len(omitted) == 2
    assert {(r["uid"], r["draw"], r["model"]) for r in omitted} == {(original.PERSIST_IDS[1], 2, q.MAX)}
    assert {r["path"] for r in omitted} == {"selected", "full"}
    old = original.RUN / "A2PersistBench0Max"
    assert (old / "STOP").exists() and not list(old.glob("visible/*/record.json"))
    with sqlite3.connect((old/"samples.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        assert db.execute("SELECT count(*) FROM samples").fetchone()[0] == 0
    wires = []
    for row in omitted:
        body = plan["cases"][row["uid"]]["repeats"][row["draw"]][row["path"]]
        wire = dict(body, model=q.MAX)
        assert request_sha(wire) == row["request_sha256"]
        wires.append((row,wire))
    modes = {(w["temperature"],w["max_tokens"]) for _,w in wires}
    assert len(modes) == 1
    temp, cap = modes.pop()
    protocol = dict(experiment=RUN.name, model=q.MAX, concurrency=1, spacing_seconds=3.2,
                    automatic_retries=0, idle_timeout=CONNECT_OR_READ_TIMEOUT, failures_to_stop=FAILURES_TO_STOP,
                    stages={STAGE:{"temperature":temp,"max_tokens":cap}})
    manifest = dict(protocol=protocol, units=[
        dict(unit=dict(stage=STAGE,root_id=row["uid"],method=row["path"],replicate=2,
                       protocol_sha256=q.sha(protocol)),request=wire)
        for row,wire in sorted(wires,key=lambda a:a[0]["path"])])
    return dict(source_actor_plan=q.sha(plan), manifest=manifest, service=plan["service_reference_sha256"],
                implementation={f.name:q.sha(f.read_bytes()) for f in
                    (Path(__file__),HERE/"guarded_transport.py",HERE/"CONTINUATION.md")})


def execute(frozen):
    with q.probe.runner_lock(RUN/"runner.lock"):
        sampler = GuardedSampler(RUN/STAGE, frozen["manifest"])
        try:
            assert sampler.reference_sha == frozen["service"]
            for item in frozen["manifest"]["units"]:
                if sampler.control.stopped():
                    break
                try:
                    sampler.perform(item["unit"],item["request"])
                except RuntimeError as e:
                    print(item["unit"]["method"],str(e),flush=True)
                else:
                    print(item["unit"]["method"],"returned",flush=True)
        finally:
            sampler.close()


def report(frozen):
    q.probe.OUT, q.probe.RUN = PRIVATE,RUN
    q.probe.freeze(PRIVATE/f"{STAGE}_MANIFEST.json",frozen["manifest"])
    receipts = q.probe.stage_receipts(STAGE)
    rows = []
    for item in frozen["manifest"]["units"]:
        unit = item["unit"]
        rec, answer = receipts[unit["root_id"],unit["method"]]
        rows.append(dict(uid=unit["root_id"],path=unit["method"],draw=unit["replicate"],model=q.MAX,
                         status=rec["status"] if rec else "UNISSUED",request_sha256=q.sha(item["request"]),
                         usage=(rec.get("usage") or {}).get("total_tokens") if rec else None,
                         error=rec.get("error") if rec else None,answer_sha256=q.sha(answer) if answer else None))
    result = dict(rows=rows,states=Counter(r["status"] for r in rows),
                  tokens=sum(r["usage"] or 0 for r in rows))
    (HERE/"CONTINUATION_RECEIPTS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(result["states"],result["tokens"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action",choices=("freeze","run","report"))
    args = cli.parse_args()
    frozen = prepare()
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    if args.action == "freeze":
        q.probe.freeze(PRIVATE/"FREEZE.json",frozen)
    else:
        assert q.read(PRIVATE/"FREEZE.json") == frozen
        (execute if args.action == "run" else report)(frozen)
