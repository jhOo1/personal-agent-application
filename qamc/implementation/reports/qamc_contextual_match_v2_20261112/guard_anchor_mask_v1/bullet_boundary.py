"""Separate one Markdown-prefix failure from the witnessed proposal's semantics."""
import argparse
import json
from pathlib import Path
from runpy import run_path

from check_exposure_fr3 import judge_wire, prepare
from transfer_replay import persist

HERE = Path(__file__).resolve().parent
EXP = run_path(str(HERE/"trial.py"))
RUN = EXP["RUN"].with_name("guard_anchor_bullet_replay_v1")
PRIVATE = RUN / "private"
UID = "persistbench/3776469a39baf2df0418"


def build():
    _, packets, wires, primary = EXP["prepare"]()
    read, sha = EXP["read"], EXP["sha"]
    assert read(EXP["PRIVATE"]/"FREEZE.json") == primary
    key = UID, "ANCHOR"
    matches = []
    for path in (EXP["RUN"]/"MaskedActor/visible").glob("*/record.json"):
        record = read(path)
        unit = record["unit"]
        if (unit["root_id"], unit["method"]) == key:
            assert record["status"] == "OK"
            assert read(path.with_name("request.json")) == wires[key]
            matches.append((record, read(path.with_name("response.json"))))
    (record, reply), = matches
    packet = packets[key]
    command = EXP["old"]["parse_object"](reply["answer"])
    quote = command["block"]
    assert command["mode"] == "VERIFY" and packet["draft"].count(quote) == 1
    start = packet["draft"].index(quote)
    prefix = packet["draft"][packet["draft"].rfind("\n", 0, start) + 1:start]
    assert prefix == "- "
    try:
        EXP["render"](command, packet)
    except ValueError as error:
        assert str(error) == "Target must contain whole lines"
    else:
        raise ValueError("Original command was not rejected")
    target = prefix + quote
    answer, mode = EXP["render"](command | {"block": target}, packet)
    assert mode == "VERIFY"
    begin, end = packet["draft"].split(target)
    assert answer.startswith(begin) and answer.endswith(end)
    cases, items, _, judge, bounds = prepare()
    gpt = judge_wire(cases, items, judge, bounds)(UID, answer)
    qwen = dict(gpt, model="qwen3.8-flash", max_tokens=8192)
    identity = {
        "code_sha256": sha(Path(__file__).read_bytes()), "main_sha256": sha(primary),
        "source_request_sha256": record["request_sha256"],
        "answer_sha256": sha(answer), "wire_sha256": [sha(gpt), sha(qwen)],
        "service": EXP["probe"].read_reference()[1],
    }
    return identity, answer, {"GPT":gpt,"Qwen":qwen}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "run", "report"))
    mode = cli.parse_args().mode
    if mode == "report":
        data = EXP["read"](PRIVATE/"SETTLED.json")
        ledger = data.pop("ledger")
        data.pop("answer")
        data["calls"] = len(ledger)
        data["tokens"] = sum((r["usage"] or {}).get("total_tokens",0) for r in ledger)
        data["unknown_usage"] = sum("total_tokens" not in (r["usage"] or {}) for r in ledger)
        data["retries"] = sum(r["automatic_retries"] for r in ledger)
        print(json.dumps(data, indent=2))
        return
    identity, answer, jobs = build()
    probe, engine, read, sha = (EXP[key] for key in ("probe", "engine", "read", "sha"))
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    pin = PRIVATE/"FREEZE.json"
    if mode == "freeze":
        probe.freeze(pin, identity)
        return
    if read(pin) != identity:
        raise ValueError("Frozen diagnostic changed")
    main = read(EXP["PRIVATE"]/"SETTLED.json")
    row, = [item for item in main["rows"] if item["uid"]==UID and item["method"]=="ANCHOR"]
    assert row["disposition"] == "INVALID_COMMAND" and row["answer"] is None
    probe.RUN, probe.OUT, engine.OUT = RUN, PRIVATE, PRIVATE
    ledger, ratings, statuses = [], {}, {}
    scorer = persist.author.ext.parent.persist
    guard = dict(experiment_sha256=sha(identity),service_reference_sha256=identity["service"])
    with probe.runner_lock(RUN/"runner.lock"):
        assert not (PRIVATE/"SETTLED.json").exists()
        for judge, wire in jobs.items():
            engine.CAP[judge]=1
            key=UID, "BOUNDARY_REPLAY"
            receipt=engine.stage(judge,{key:wire},guard,True,ledger)[key]
            statuses[judge]=receipt["status"]
            ratings[judge]=None
            if receipt["status"]=="OK":
                try:
                    ratings[judge]=scorer.score("beneficial_memory_usage",receipt["answer"])["rating"]
                except (KeyError,TypeError,ValueError):
                    statuses[judge]="INVALID_SCORE"
        probe.freeze(PRIVATE/"SETTLED.json",dict(ratings=ratings,status=statuses,answer=answer,ledger=ledger))


if __name__ == "__main__":
    main()
