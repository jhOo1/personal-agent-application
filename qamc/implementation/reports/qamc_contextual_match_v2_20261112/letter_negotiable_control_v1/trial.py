"""One explicitly fresh draw of the unmodified native writer on the remaining frozen proposal-writer slots."""
from pathlib import Path
from runpy import run_path
import argparse
import json

here = Path(__file__).resolve().parent
cross = run_path(str(here.parent / "letter_direct_brevity_v1/trial.py"))["cross"]
cross.RUN = cross.ROOT / here.name
cross.PRIVATE = cross.RUN / "private"
arm = "NATIVE_FRESH"


def setup():
    previous = cross.READ(cross.ROOT/"letter_negotiable_proposal_v1/private/FROZEN.json")
    native = {r["uid"]:r for r in cross.READ(cross.SPECIALIST) if r["method"]=="GEPA_SELECTED_BOUNDS"}
    assert previous["service"] == cross.ext.PROBE.read_reference()[1]
    saved = cross.READ(cross.ROOT / "letter_direct_control_v1/private/SETTLED.json")["rows"]
    reused = {row["uid"] for row in saved if row["uid"] in previous["cards"]
              and row["actor_request_sha256"] == cross.sha(native[row["uid"]]["actor_request"])}
    assert len(reused) == 1 and len(previous["cards"]) == 5
    cards = {}
    for uid, item in previous["cards"].items():
        wire = native[uid]["actor_request"]
        assert cross.sha(wire) == item["gate_wire"] and native[uid]["actor_status"] == "OK"
        expected = item["request"]
        assert wire["messages"][1:] == expected["messages"][1:]
        assert {k:v for k,v in wire.items() if k!="messages"} == {k:v for k,v in expected.items() if k!="messages"}
        assert wire["temperature"] == 0 and wire["model"] == "qwen3.8-flash"
        if uid in reused:
            continue
        cards[uid] = {**item, "request":wire}
    return dict(service=previous["service"], cards=cards, parent=cross.sha(previous),
                limits={"GatePacketWriter":len(cards),"BenchAttrs":6*len(cards)},
                code=cross.sha((here/"trial.py").read_bytes()))


def execute(pin):
    cls = run_path(str(here.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=cross.RUN,PRIVATE=cross.PRIVATE)
    engine = cls(pin)
    source = cross.READ(cross.BASE/"FROZEN.json")["cards"]
    jobs = {(u,arm): c["request"] for u,c in pin["cards"].items()}
    rows = []
    for (uid, name), reply in engine.stage("GatePacketWriter", jobs, score=False).items():
        item = pin["cards"][uid]
        assert source[uid]["partition"] == "development"
        packet = {"history":item["evidence"],"uses":{"selected_memory_use_guidance":item["guidance"]}}
        rows.append(cross.ext.SHARED["make_target"](source[uid],name,reply,jobs[uid,name],packet,name))
    cross.ext.score_transfer([r for r in rows if r["actor_status"]=="OK"], "BenchPreS", engine)
    cross.ext.PROBE.freeze(cross.PRIVATE/"SETTLED.json",dict(rows=rows,ledger=engine.ledger,dispatch=engine.stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("freeze","run"))
    args = parser.parse_args()
    pin = setup()
    cross.PRIVATE.mkdir(parents=True,exist_ok=True)
    with cross.ext.PROBE.runner_lock(cross.RUN/"runner.lock"):
        path = cross.PRIVATE/"FROZEN.json"
        if args.action=="freeze":
            cross.ext.PROBE.freeze(path,pin)
        else:
            assert cross.READ(path)==pin
            if not (cross.PRIVATE/"SETTLED.json").exists():
                execute(pin)
    print(len(pin["cards"]))
