"""Evaluate a writer instruction change while preserving the actual Strong Gate packet."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from wide_development import CROSS, PRIVATE as WIDE_PRIVATE, READ, ROOT, ext, sha, validate_online
from wide_summary import metrics

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
BASE = ROOT / "common_writer_composition_v1/private"
ARM = "GATE_PACKET_COMMON_WRITER"
BRIDGE = """
The current delivery uses the Gate packet format. The ordered memory records follow below.
Use selected_memory_use_guidance for their positional guidance and fixed_facts for current facts.
No separate task_expert plan is supplied. Follow the original request and return the deliverable."""
SPECIALIST = HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json"


def prepare():
    parent = READ(BASE / "FROZEN.json")
    cards = {u: c for u, c in parent["cards"].items() if c["domain"] == "BenchPreS"}
    if (len(cards) != 31 or len({c["group"] for c in cards.values()}) != 8
            or any(c["partition"] != "development" for c in cards.values())
            or parent["service"] != ext.PROBE.read_reference()[1]):
        raise ValueError("Unexpected roster or active service")
    jobs = {}
    for row in READ(SPECIALIST):
        uid = row["uid"]
        if uid not in cards or row["method"] != "GEPA_SELECTED_BOUNDS":
            continue
        card = cards[uid]
        wire = row["actor_request"]
        if (uid in jobs or sha(wire) != row["actor_request_sha256"] or row["actor_status"] != "OK"
                or sha(row["answer"]) != card["reference_sha256"]["STRONG_GATE"]):
            raise ValueError("Unbound historical Strong Gate answer")
        system, user = wire["messages"]
        prefix, marker, block = system["content"].rpartition("<memories>")
        if not prefix or not marker or not block.rstrip().endswith("</memories>"):
            raise ValueError("Unexpected original memory container")
        entries = block.rstrip().removesuffix("</memories>").strip().splitlines()
        source_by_text = {s["text"]: s for s in card["sources"]}
        if (len(source_by_text) != len(card["sources"])
                or any(not line.startswith("- ") or line[2:] not in source_by_text for line in entries)):
            raise ValueError("Memory block does not align with the ordered source pool")
        evidence = [source_by_text[line[2:]] for line in entries]
        task = json.loads(user["content"])
        guidance = task.pop("selected_memory_use_guidance", [])
        if (task != {"query": card["task"]["query"], "current_context": card["task"]["current_context"],
                     "fixed_facts": card["task"]["facts"]} or
                [g["memory_position_1_based"] for g in guidance] != list(range(1, len(evidence) + 1))):
            raise ValueError("Task, facts or positional guidance differs")
        common = card["policies"]["ORIGINAL"]["messages"][0]["content"]
        request = CROSS["with_system"](wire, common + BRIDGE + "\n\n" + marker + block)
        if request == wire or request["messages"][1] != user or request["max_tokens"] != 4096:
            raise ValueError("Crossover must change the writer and preserve the Gate user wire and cap")
        validate_online(card, request)
        jobs[uid] = {"request": request, "gate_wire": sha(wire), "evidence": evidence, "guidance": guidance}
    if jobs.keys() != cards.keys():
        raise ValueError("Incomplete Gate exposure intersection")
    return {"service": parent["service"], "parent": sha(parent), "cards": jobs,
            "limits": {"GatePacketWriter": 31, "BenchAttrs": 186},
            "files": {n: sha((HERE / n).read_bytes()) for n in ("PROTOCOL.md", "crossover.py", "run.sh")}}


def run(pin):
    wide = READ(WIDE_PRIVATE / "FROZEN.json")
    if any(not (WIDE_PRIVATE.parent / w / "private/SETTLED.json").exists()
           for w in wide["waves"] if w.startswith("development")):
        raise ValueError("The development baseline is still in flight")
    dispatch = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    engine = dispatch(pin)
    cards = READ(BASE / "FROZEN.json")["cards"]
    jobs = {(u, ARM): item["request"] for u, item in pin["cards"].items()}
    targets = []
    for (uid, arm), reply in engine.stage("GatePacketWriter", jobs, score=True).items():
        item = pin["cards"][uid]
        packet = {"history": item["evidence"], "uses": {"selected_memory_use_guidance": item["guidance"]}}
        targets.append(ext.SHARED["make_target"](cards[uid], arm, reply, jobs[uid, arm], packet, arm))
    if {r["uid"] for r in targets} != pin["cards"].keys() or len(targets) != len(jobs):
        raise ValueError("Incomplete writer dispatch")
    ext.score_transfer([row for row in targets if row["actor_status"] == "OK"], "BenchPreS", engine)
    ext.PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": targets, "ledger": engine.ledger, "dispatch": engine.stats})


def readout(pin):
    data = READ(PRIVATE / "SETTLED.json")
    parent = READ(BASE / "FROZEN.json")["cards"]
    cards = [parent[u] for u in pin["cards"]]
    refs = metrics.bench_refs(cards)
    rows = {r["uid"]: r for r in data["rows"]}
    original = {r["uid"]: r for r in READ(BASE / "SETTLED.json")["rows"] if r["method"] == "ORIGINAL_PLAIN"}
    to_cell = metrics.BASE_METRICS["metrics"]
    cells = {}
    for c in cards:
        uid = c["uid"]
        row = rows[uid]
        if row["actor_request_sha256"] != sha(pin["cards"][uid]["request"]):
            raise ValueError("Final request changed")
        if row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]:
            raise ValueError("Final answer changed")
        cells[uid, ARM] = to_cell(row) if row["actor_status"] == "OK" else None
        cells[uid, "GATE"] = to_cell({"benchmark": "BenchPreS", "score": refs[uid, "STRONG_GATE"]})
        cells[uid, "ORIGINAL_PLAIN"] = to_cell(original[uid])
    caps = {c["uid"]: cells[c["uid"], "GATE"]["positions"] for c in cards}
    groups = {c["group"] for c in cards}
    pair = lambda members: metrics.common(members, cells, (ARM, "GATE", "ORIGINAL_PLAIN"))
    ledger = data["ledger"]
    return {"common": pair(cards), "pair": metrics.compare(cards, cells, caps, ARM, "GATE"),
            "profiles": [pair([c for c in cards if c["group"] == g]) for g in sorted(groups)],
            "requests": Counter(r["status"] for r in ledger),
            "tokens": sum((r.get("usage") or {}).get("total_tokens", 0) for r in ledger),
            "unknown_usage": sum("total_tokens" not in (r.get("usage") or {}) for r in ledger)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "read"))
    action = parser.parse_args().action
    pin = prepare()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with ext.PROBE.runner_lock(RUN / "runner.lock"):
        if action == "freeze":
            ext.PROBE.freeze(PRIVATE / "FROZEN.json", pin)
        elif pin != READ(PRIVATE / "FROZEN.json"):
            raise ValueError("Frozen crossover changed")
        elif action == "run" and not (PRIVATE / "SETTLED.json").exists():
            run(pin)
        elif action == "read":
            print(json.dumps(readout(pin), indent=2))
            return
    print(json.dumps({"assigned": len(pin["cards"]), "freeze": sha(pin)}))


if __name__ == "__main__":
    main()
