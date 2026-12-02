"""Freeze, execute or replay the 31-letter reverse writer transfer."""
import argparse
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "b2_writer_plan_opportunity_v1"
sys.path.insert(0, str(OLD))
old = run_path(str(OLD / "trial_plan.py"))
build = run_path(str(HERE / "writer_layout.py"))["writer_pair"]
read, sha, require = old["READ"], old["sha"], old["require"]
review = old["review"]
arms = ("COMMON_WRITER", "GATE_WRITER")
run = old["ROOT"] / HERE.name
private = run / "private"


def setup():
    original, _, render, base, cases, protocol, gates = old["setup"]()
    _, _, inputs, _, _, _ = review.collect()
    archive = read(HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
    prefixes = set()
    for row in archive:
        if row["uid"] in inputs and row["method"] == "GEPA_SELECTED_BOUNDS":
            reference = row["actor_request"]
            require(sha(reference) == row["actor_request_sha256"], "Archived Gate wire changed")
            prefix, boundary, tail = reference["messages"][0]["content"].partition("<memories>")
            require(boundary and tail.rstrip().endswith("</memories>"), "Invalid Gate wrapper")
            prefixes.add((row["uid"],prefix))
    require(len(prefixes) == 31 and len({p for _,p in prefixes}) == 1, "Gate system not shared")
    prefix = next(iter(prefixes))[1]
    jobs = {}
    for index,uid in enumerate(sorted(inputs,key=lambda u:sha(["reverse-transfer-order",u]))):
        wire, _, packet = inputs[uid]
        require(sha(wire) == base[uid]["actor_request_sha256"] and wire["model"] == "qwen3.8-flash"
                and wire["max_tokens"] == 8192 and not wire.get("tools"), "Wrong source writer")
        pair = dict(zip(arms,build(wire,prefix)))
        for arm in (arms if index % 2 == 0 else arms[::-1]):
            jobs[uid,arm] = pair[arm]
        common,gate = (pair[a] for a in arms)
        require(common["messages"][1] == gate["messages"][1], "Different user information")
        contents = json.loads(common["messages"][1]["content"])
        original_sources = packet["history"]
        require(contents.pop("history") == [{"memory_id":e["memory_id"],"memory_position_1_based":i}
                for i,e in enumerate(original_sources,1)], "IDs or order changed")
        require(contents == {k:v for k,v in packet.items() if k != "history"}, "Source-independent fields changed")
        block = gate["messages"][0]["content"][len(prefix):]
        require(common["messages"][0]["content"] == wire["messages"][0]["content"]+"\n\n"+block,
                "Source block differs")
    pins = {**original, "cards":{u:{**c,"active":True} for u,c in original["cards"].items()},
            "layout":"single source block and ordered ID map", "writer_prefix":sha(prefix),
            "limits":{"PlanWriter":62,"BenchAttrs":372}, "wires":sha(sorted((u,a,sha(w)) for (u,a),w in jobs.items())),
            "frozen_sources":{n:sha((HERE/n).read_bytes()) for n in ("trial_plan.py","writer_layout.py","PROTOCOL.md","run.sh")}}
    return pins,jobs,render,base,cases,protocol,gates


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("freeze","run","read"))
    parser.add_argument("--registration")
    args=parser.parse_args()
    live=args.phase=="run" and not (private/"SETTLED.json").exists()
    if not live:
        sys.addaudithook(review.offline)
    bundle=setup()
    pin=bundle[0]
    os.umask(0o077)
    private.mkdir(parents=True,exist_ok=True)
    if not (run/".gitignore").exists():
        (run/".gitignore").write_text("*\n")
    with old["ext"].PROBE.runner_lock(run/"runner.lock"):
        if args.phase=="freeze":
            old["ext"].PROBE.freeze(private/"FROZEN.json",pin)
            old["ext"].PROBE.freeze(HERE/"REGISTRATION.json",{"freeze":sha(pin),"tasks":31,
                "profiles":8,"limits":pin["limits"],"writer_prefix":pin["writer_prefix"],"wires":pin["wires"]})
            print(sha(pin))
            return
        require(read(private/"FROZEN.json")==pin and read(HERE/"REGISTRATION.json")["freeze"]==sha(pin),
                "Registered input changed")
        if live:
            require(args.registration==sha(pin) and old["ext"].PROBE.read_reference()[1]==pin["service"],
                    "Submission requires the registered service and digest")
        with patch.dict(old["replay"].__globals__,HERE=HERE,RUN=run,PRIVATE=private,
                        FRESH=arms[0],HIDDEN=arms[1],ARMS=arms):
            result=old["replay"](bundle,live)
            if live:
                old["ext"].PROBE.freeze(private/"SETTLED.json",result)
            require(result==read(private/"SETTLED.json"), "Offline physical replay differs")
            report=old["summarize"](bundle,result)
        print(json.dumps({**report,"physical_cost":result["physical_cost"]},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
