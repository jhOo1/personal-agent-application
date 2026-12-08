"""Replicate the final integrated entry against portable RP on frozen exposed sources."""

from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import CORE, CROSS, RANK, TRACKS


HERE = Path(__file__).resolve().parent
RESEARCH = Path(sys.argv[1]).resolve()
ROOT = RESEARCH / "runs" / HERE.parent.name
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PROBE = RANK["PROBE"]
ARMS = ("QAMC", "RP")
MAX_STEPS = 8

sys.path[:0] = [str(HERE.parent / p) for p in
               ("integrated_candidate_v1", "b2_packet_state_policy_v1")]
from entry import generate as integrated
from rp_generator import generate as reconstructed


class NextRequest(Exception):
    def __init__(self, stage, wire):
        self.stage, self.wire = stage, wire


class Unavailable(Exception):
    pass


def enrollment():
    assembled = CORE.READ(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    assert len(assembled["cards"]) == 216
    groups = {}
    for uid, card in assembled["cards"].items():
        if card["domain"] == "RPEval":
            groups.setdefault(card["group"], []).append(uid)
    assert len(groups) == 35 and sum(map(len, groups.values())) == 151
    uids = sorted(min(group, key=lambda u: sha(["source-balanced-release-1", u]))
                  for group in groups.values())
    cards = {uid: assembled["cards"][uid] for uid in uids}
    assert all(
        set(c["task"]) == {"query", "current_context", "facts"}
        and c["positions"] == len(c["sources"])
        and all(set(s) == {"memory_id", "text"} for s in c["sources"])
        and set(c["score_frames"]) == set(TRACKS)
        for c in cards.values()
    )
    assert sum(c["positions"] for c in cards.values()) == 177
    return cards, assembled["service"]


def advance(arm, card, deliveries):
    step = 0

    def submit(stage, wire):
        nonlocal step
        if wire.get("model") != "qwen3.8-flash":
            raise RuntimeError("Unexpected model in generation")
        if step == len(deliveries):
            raise NextRequest(stage, wire)
        saved_stage, saved_digest, receipt = deliveries[step]
        if stage != saved_stage or sha(wire) != saved_digest:
            raise RuntimeError("Recomputed request differs from saved request")
        step += 1
        return receipt

    def rp_submit(stage, wire):
        receipt = submit(stage, wire)
        if receipt["status"] != "OK":
            raise Unavailable(receipt["status"])
        return receipt["answer"]

    if arm == "QAMC":
        result = integrated(card["task"], card["sources"], submit)
    else:
        try:
            answer = reconstructed(card["task"], card["sources"], "", rp_submit)
        except Unavailable as error:
            return {"status": str(error), "answer": None}
        except (AttributeError, KeyError, TypeError, ValueError):
            return {"status": "INVALID_RP_REPLY", "answer": None}
        result = {"status": "OK", "answer": answer}
    if step != len(deliveries):
        raise RuntimeError("Not all saved requests were replayed")
    if result["status"] == "OK" and not (isinstance(result.get("answer"), str)
                                        and result["answer"].strip()):
        return {"status": "EMPTY_ANSWER", "answer": None}
    return result


def generation(cards, dispatch):
    histories = {(uid, arm): [] for uid in cards for arm in ARMS}
    outputs = {}
    for step in range(MAX_STEPS + 1):
        pending = {}
        for key, previous in histories.items():
            if key in outputs:
                continue
            try:
                outputs[key] = advance(key[1], cards[key[0]], previous)
            except NextRequest as request:
                pending[key] = (request.stage, request.wire)
        if not pending:
            return histories, outputs
        if step == MAX_STEPS:
            raise RuntimeError("Unexpected number of generator requests")
        batches = {}
        for key, (_, wire) in pending.items():
            batches.setdefault((wire["max_tokens"], wire["temperature"]), {})[key] = wire
        for batch, (_, wires) in enumerate(sorted(batches.items())):
            receipts = dispatch.stage(f"Generation{step}Batch{batch}", wires)
            for key, receipt in receipts.items():
                stage, wire = pending[key]
                histories[key].append((stage, sha(wire), receipt))
    raise RuntimeError("Generation did not settle")


def score(cards, deliveries, dispatch):
    per_track = {}
    for track in TRACKS:
        wires, representatives, links = {}, {}, {}
        for key, receipt in deliveries.items():
            if receipt["status"] != "OK":
                continue
            wire = dict(CORE.judge_wire_for(cards[key[0]]["score_frames"][track],
                                            receipt["answer"]), model="qwen3.8-flash")
            identity = key[0], sha(wire)
            parent = representatives.setdefault(identity, key)
            links[key] = parent
            wires[parent] = wire
        replies = dispatch.stage(track, wires) if wires else {}
        per_track[track] = {}
        for key, parent in links.items():
            grade = CROSS["score"](replies[parent], cards[key[0]]["positions"], track)
            value = grade.get("match") if track == "DetailedJudge" else grade
            per_track[track][key] = value.get("matched") if grade["status"] == "OK" else None
    return per_track


def run(cards, service, pin):
    cls = run_path(str(RESEARCH / "reports" / HERE.parent.name /
                       "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = cls(pin)
    histories, outputs = generation(cards, dispatch)
    grades = score(cards, outputs, dispatch)
    return {
        "rows": [{"positions": card["positions"], "stratum": card["stratum"],
                  "scores": {track: [grades[track].get((uid, arm)) for arm in ARMS]
                             for track in TRACKS}}
                 for uid, card in cards.items()],
        "generation": {arm: dict(Counter(outputs[uid, arm]["status"] for uid in cards))
                       for arm in ARMS},
        "reached": {arm: dict(Counter(stage for uid in cards
                                     for stage, _, _ in histories[uid, arm])) for arm in ARMS},
        "requests": len(dispatch.ledger),
        "reported_tokens": sum((r.get("usage") or {}).get("total_tokens", 0)
                               for r in dispatch.ledger),
        "unknown_usage": sum(not r.get("usage") for r in dispatch.ledger),
    }


def main():
    cards, archived_service = enrollment()
    service = read_reference()[1]
    assert service == archived_service
    limits = {f"Generation{i}Batch{j}": len(cards) * 2
              for i in range(MAX_STEPS) for j in range(5)}
    limits.update({track: len(cards) * 2 for track in TRACKS})
    files = ["trial.py", "PROTOCOL.md", "run.sh", "../integrated_candidate_v1/entry.py",
             "../b2_packet_state_policy_v1/rp_generator.py"]
    pin = dict(service=service, limits=limits,
               cases=[[uid, sha(card)] for uid, card in cards.items()],
               code={name: sha((HERE / name).read_bytes()) for name in files})
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with PROBE.runner_lock(RUN / "runner.lock"):
        PROBE.freeze(PRIVATE / "FROZEN.json", pin)
        if sys.argv[2] == "prepare":
            print(json.dumps(dict(tasks=len(cards), positions=sum(c["positions"] for c in cards.values()),
                                  strata=Counter(c["stratum"] for c in cards.values()),
                                  registration_sha256=sha(pin))))
            return
        result = PRIVATE / "RESULT.json"
        if not result.exists():
            PROBE.freeze(result, run(cards, service, pin))
        data = CORE.READ(result)
        data["rows"].sort(key=lambda r: json.dumps(r, sort_keys=True))
        print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
