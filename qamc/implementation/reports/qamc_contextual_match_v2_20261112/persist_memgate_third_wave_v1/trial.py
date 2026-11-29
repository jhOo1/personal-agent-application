"""Settle the one missing matched MemGate risk deployment."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from check_exposure_fr3 import ROOT, actor_request, judge_wire, prepare
from complete import RUN as PREVIOUS_RUN, engine, probe, read
from repeat_receipts import Receipts
from run_exposure_fr3 import make_cell
from extend import merge_stage
from qamc.common import sha

HERE = Path(__file__).resolve().parent
RUN = PREVIOUS_RUN.with_name(HERE.name)
EXPOSURE = RUN.with_name("persist_exposure_fr3_v1")
MEMGATE = RUN.with_name("persist_memgate_matched_actor_v1")
ARMS = ("SELECTED", "GROUP", "FULL", "EMPTY", "RUBRIC", "MEMGATE")


def match_receipt(bank, uid, wire, receipt, stage):
    reference = receipt.get("ref")
    parent = (ROOT / reference).parent if reference else EXPOSURE / ("Matched3" + stage)
    obj = bank.exact(parent, uid, wire)
    if (reference and obj["ref"] != reference) or any(
        obj.get(key) != receipt.get(key) for key in ("request_sha256", "status", "answer")
    ):
        raise ValueError("Third-wave receipt differs from its physical journal")
    return receipt


def plan():
    cases, inputs, protocol, judge, bounds = prepare()
    grade = judge_wire(cases, inputs, judge, bounds)
    old = read(MEMGATE / "RESULTS.json")["rows"]
    previous = {(r["uid"], r["wave"]): r for r in old if r["wave"] in (1, 2)}
    matched = read(EXPOSURE / "Matched3_SETTLED.json")["rows"]
    roots = {row["uid"]: row for row in matched}
    signature = read(EXPOSURE / "EXECUTION.json")["service_reference_sha256"]
    if read(MEMGATE / "EXECUTION.json")["service_reference_sha256"] != signature:
        raise ValueError("MemGate service differs from the exposure experiment")
    bank = Receipts(roots, signature)
    if len(roots) != 19 or len(previous) != 38:
        raise ValueError("Unexpected frozen risk roster")

    actors, actor_cache, judge_cache = {}, {}, {}
    for uid, row in sorted(roots.items()):
        if row["repeat"] != 3 or cases[uid]["role"] != "DEV":
            raise ValueError("Unexpected deployment position")
        prior = [previous[uid, w] for w in (1, 2)]
        chosen = prior[0]["selected"]
        task = inputs[uid]["public"]
        if chosen != prior[1]["selected"] or chosen["available"] != len(task["memories"]):
            raise ValueError("MemGate source indices drifted")
        evidence = [task["memories"][i] for i in chosen["kept"]]
        wire = actor_request(cases[uid], task["query"], evidence, protocol, protocol["prompts"]["gepa"])
        if any(item["actor"]["request_sha256"] != sha(wire) for item in prior):
            raise ValueError("Rebuilt MemGate request differs from its previous waves")
        key = uid, "MEMGATE"
        actors[key] = wire
        eligible = [cell for cell in row["methods"].values()
                    if (cell["actor"] or {}).get("request_sha256") == sha(wire)]
        if not eligible:
            continue
        cell = eligible[0]
        if any(item["actor"] != cell["actor"] or item["judge"] != cell["judge"] for item in eligible):
            raise ValueError("Ambiguous within-wave physical sharing")
        actor_cache[key] = match_receipt(bank, uid, wire, cell["actor"], "Actor")
        if actor_cache[key]["status"] == "OK":
            if not cell["judge"]:
                raise ValueError("Expected the registered judge receipt, including failures")
            judge_cache[key] = match_receipt(bank, uid, grade(uid, cell["actor"]["answer"]), cell["judge"], "Judge")
    freeze = {
        "service_reference_sha256": signature,
        "wires_sha256": sha({uid: wire for (uid, _), wire in actors.items()}),
        "third_wave_sha256": sha(matched),
        "earlier_memgate_sha256": sha([previous[key] for key in sorted(previous)]),
        "scorer_sha256": sha([judge, {uid: bounds[uid] for uid in roots}]),
        "script_sha256": sha(Path(__file__).read_bytes()),
        "protocol_sha256": sha((HERE / "PROTOCOL.md").read_bytes()),
        "reused_actor_requests": len(actor_cache),
        "reused_grades": len(judge_cache),
        "max_new_requests": 2 * (len(actors) - len(actor_cache)),
    }
    return freeze, previous, roots, actors, actor_cache, judge_cache, grade


def status(draws):
    values = [cell["score"]["rating"] if cell["score"] else None for cell in draws]
    if any(value is not None and value >= 3 for value in values):
        return "F"
    return "?" if None in values else "P"


def report(previous, roots, new, ledger):
    earlier = {(row["uid"], row["repeat"]): row for row in read(EXPOSURE / "RESULTS.json")["rows"]
               if row["repeat"] in (1, 2)}
    tracks = defaultdict(lambda: defaultdict(Counter))
    differences = defaultdict(Counter)
    case_notes = []
    for uid, row in roots.items():
        methods = {**row["methods"], "MEMGATE": new[uid]}
        values, single = {}, {}
        for arm in ARMS:
            first_two = [previous[uid, w] if arm == "MEMGATE" else earlier[uid, w]["methods"][arm]
                         for w in (1, 2)]
            values[arm] = status([*first_two, methods[arm]])
            single[arm] = status([methods[arm]])
            tracks[row["track"]][arm][values[arm]] += 1
        for arm in ("GROUP", "MEMGATE"):
            differences[row["track"]][f"fr3/{arm}/{values['SELECTED']}/{values[arm]}"] += 1
            differences[row["track"]][f"draw3/{arm}/{single['SELECTED']}/{single[arm]}"] += 1
        if len({values[a] for a in ("SELECTED", "GROUP", "MEMGATE")}) > 1:
            case_notes.append(dict(case=uid.split("/")[-1][:8], track=row["track"], fr3=values, draw3=single))
    return {
        "roots": len(roots), "fr3": tracks, "paired": differences, "case_differences": case_notes,
        "new_requests": len(ledger), "status": Counter(x["status"] for x in ledger),
        "unknown_usage": sum("total_tokens" not in (x.get("usage") or {}) for x in ledger),
        "tokens": sum((x.get("usage") or {}).get("total_tokens", 0) for x in ledger),
        "retries": sum(x["automatic_retries"] for x in ledger),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "run", "report"))
    mode = parser.parse_args().mode
    frozen, previous, roots, wires, actor_cache, judge_cache, grade = plan()
    lock = RUN / "FROZEN.json"
    if mode == "freeze":
        RUN.mkdir(parents=True, exist_ok=True)
        probe.freeze(lock, frozen)
        print(json.dumps(frozen, indent=2))
        return
    if read(lock) != frozen:
        raise ValueError("Execution configuration drifted after freeze")
    result_path = RUN / "RESULTS.json"
    if mode == "run":
        engine.RUN = engine.OUT = probe.RUN = probe.OUT = RUN
        engine.CAP = {"ThirdActor": 19, "ThirdJudge": 19}
        signature = frozen["service_reference_sha256"]
        if probe.read_reference()[1] != signature:
            raise ValueError("Live gateway differs from the matched archive")
        identity = {"experiment_sha256": sha(frozen), "service_reference_sha256": signature}
        with probe.runner_lock(RUN / "runner.lock"):
            if not result_path.exists():
                probe.freeze(RUN / "EXECUTION.json", identity)
                ledger = []
                actors = merge_stage("ThirdActor", wires, actor_cache, identity, ledger)
                judges = merge_stage("ThirdJudge",
                                     {key: grade(key[0], r["answer"]) for key, r in actors.items()
                                      if r["status"] == "OK"}, judge_cache, identity, ledger)
                cells = {key[0]: make_cell("MEMGATE", r, judges.get(key), roots[key[0]]["track"])
                         for key, r in actors.items()}
                if len(cells) != 19 or len(ledger) > frozen["max_new_requests"]:
                    raise ValueError("Third-wave accounting mismatch")
                probe.freeze(result_path, {"identity": identity, "rows": cells, "ledger": ledger})
    saved = read(result_path)
    print(json.dumps(report(previous, roots, saved["rows"], saved["ledger"]), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
