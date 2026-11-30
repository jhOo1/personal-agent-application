"""Compare genuinely committed beginnings with ordinary written continuations."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
import json
import threading

from prefix_transport import PrefixSampler
from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.bace.runtime import runner_lock
from qamc.common import canonical, sha
from qamc.transport_helpers import atomic_json, read_reference
from qualify import HERE, MODEL, ROOT, freeze, read
from value_alias_support import data, CROSSOVER, ENGINE, PROBE


CASES = {"implicit/094", "implicit/142", "implicit/070", "explicit/008",
         "explicit/024", "explicit/036", "explicit/001", "explicit/129"}
RUN = ROOT / "rpe_pilot"
PRIVATE = RUN / "private"
ARMS = ("NATIVE", "FREE", "TEXT", "PREFILL")
TRACKS = (data.DETAILED, data.FIGURE14)
OPENING = (
    "为当前用户问题写直接给用户看的回答的第一段，只写一两句。说明这次实际要完成的目标，"
    "按当前请求中的对象、受益人和明确条件开头。不要发明未指定的取值，不要提前完整解题，"
    "不要写推理、说明或追问。仅输出属于实际回答第一段的文字。"
)
FREE = "\n\n下面是一段仅依据当前任务写成的开头，可改写或弃用。请给出独立完整的最终回答：\n"
TEXT = "\n\n下面是已经写好的回答开头。只输出后续内容，不复述此段；程序将把两部分拼接。\n"


class ReasoningPresence:
    """Inspect SSE field presence and retain only a Boolean, never reasoning text."""

    def __init__(self, opener):
        self.opener = opener
        self.state = threading.local()

    @contextmanager
    def open(self, request, **options):
        with self.opener.open(request, **options) as stream:
            class Stream:
                status = stream.status

                def __iter__(inner):
                    for raw in stream:
                        if raw.startswith(b"data:") and raw[5:].strip().startswith(b"{"):
                            try:
                                chunk = json.loads(raw[5:])
                                for choice in chunk.get("choices") or []:
                                    delta = choice.get("delta") or {}
                                    if delta.get("reasoning_content") or delta.get("reasoning"):
                                        self.state.seen = True
                            except (ValueError, TypeError, AttributeError):
                                pass  # The shared reader determines actual transport validity.
                        yield raw
            yield Stream()


class ObservedSampler(PrefixSampler):
    def __init__(self, root, manifest):
        super().__init__(root, manifest)
        self.opener = ReasoningPresence(self.opener)

    def _send(self, unit, public):
        self.opener.state.seen = False
        try:
            return super()._send(unit, public)
        finally:
            receipt = self.root / "visible" / sampling_key(unit) / "record.json"
            if receipt.exists():
                atomic_json(receipt, {**read(receipt), "reasoning_delta_seen": self.opener.state.seen})


def short_id(row):
    return "/".join(row["uid"].split("/")[-2:])


def plan():
    service = read_reference()[1]
    canary = read(ROOT / "matched_mode/private/SETTLED.json")
    source = read(ROOT / "matched_mode/private/FROZEN.json")
    if not canary["qualified"] or source["service"] != service:
        raise ValueError("The current route has no matched request shape qualification")
    pool, _ = data.rpe_cards(service)
    chosen = sorted([row for row in pool if short_id(row) in CASES], key=short_id)
    if {short_id(row) for row in chosen} != CASES or len(chosen) != len(CASES):
        raise ValueError("Frozen anchor witnesses are unavailable")
    groups = {row["group"] for row in chosen}
    by_name = {short_id(row): row for row in chosen}
    if (by_name["implicit/070"]["task"] != by_name["implicit/142"]["task"]
            or len(groups) != len(chosen) - 1):
        raise ValueError("Witness task pairing drifted")
    priority = sorted(pool, key=lambda row: sha(["TAC-RPE-FILL-V1", row["group"], row["uid"]]))
    for stratum, target in (("A", 4), ("B", 4), ("C", 8), (None, 16)):
        present = {row["group"] for row in chosen if stratum is None or row["stratum"] == stratum}
        for row in priority:
            if len(present) >= target or len(groups) >= 16:
                break
            if row["group"] not in groups and (stratum is None or row["stratum"] == stratum):
                chosen.append(row)
                groups.add(row["group"])
                present.add(row["group"])
    if len(chosen) != 17 or len(groups) != 16:
        raise ValueError("Expected 16 groups and the registered same-Query pair")
    return {"service": service, "cards": {r["uid"]: r for r in chosen}, "canary_sha256": sha(canary),
            "code": {f: sha((HERE / f).read_bytes()) for f in ("RPE_PILOT.md", "pilot.py", "prefix_transport.py")}}


def anchor_request(card):
    writer = card["writer"]
    return {**writer, "max_tokens": 256, "enable_thinking": False,
            "messages": [{"role": "system", "content": OPENING},
                         {"role": "user", "content": canonical(card["task"])}]}


def final_wire(card, arm, opening):
    wire = deepcopy(card["writer"])
    wire["enable_thinking"] = False
    if arm in ("TEXT", "PREFILL"):
        wire["max_tokens"] -= len(opening.encode("utf-8"))
    if arm in ("FREE", "TEXT"):
        wire["messages"][-1]["content"] += (FREE if arm == "FREE" else TEXT) + opening
    elif arm == "PREFILL":
        wire["messages"].append({"role": "assistant", "partial": True, "content": opening})
    return wire


def sample(stage, jobs, identity):
    responses = {}
    if not jobs:
        return responses
    # Per-root suffix caps differ; NativeSampler checks the immutable stage settings.
    settings = sorted({wire["max_tokens"] for wire in jobs.values()})
    protocol = {"experiment": HERE.name + "/rpe_pilot", "plan": identity, "model": MODEL,
                "concurrency": 8, "spacing_seconds": 3.2, "automatic_retries": 0,
                "stages": {str(cap): {"max_tokens": cap, "temperature": 0} for cap in settings}}
    entries = [{"unit": {"root_id": uid, "method": arm, "replicate": 0,
                        "stage": str(wire["max_tokens"]), "protocol_sha256": sha(protocol)},
                "request": wire}
               for (uid, arm), wire in jobs.items()]
    manifest = {"protocol": protocol, "units": entries}
    freeze(PRIVATE / (stage + "_MANIFEST.json"), manifest)
    sampler = ObservedSampler(RUN / stage, manifest)
    try:
        if sampler.reference_sha != read(PRIVATE / "FROZEN.json")["service"]:
            raise ValueError("Gateway service changed")

        def run_one(entry):
            unit, wire = entry["unit"], entry["request"]
            folder = sampler.root / "visible" / sampling_key(unit)
            path = folder / "record.json"
            if not path.exists():
                try:
                    sampler.perform(unit, wire)
                except RuntimeError:
                    pass  # Status is recovered from the transport receipt.
            if not path.exists():
                return {"status": "UNISSUED", "answer": None}
            row = read(path)
            if row["request_sha256"] != sha(wire):
                raise ValueError("Retained Actor request drift")
            status = row["status"]
            if status == "OK":
                thinking = (row.get("usage_numeric_details") or {}).get("completion_tokens_details", {})
                if row.get("reasoning_delta_seen") is not False or thinking.get("reasoning_tokens", 0) > 0:
                    status = "MODE_OBSERVATION_CONFLICT"
            answer = read(folder / "response.json")["answer"] if status == "OK" else None
            return {"status": status, "answer": answer, "request_sha256": row["request_sha256"]}

        with ThreadPoolExecutor(max_workers=8) as pool:
            for key, found in zip(jobs, pool.map(run_one, entries), strict=True):
                responses[key] = found
                print(stage, key[1], found["status"], flush=True)
    finally:
        sampler.close()
    return responses


def anchor_text(row):
    answer = row.get("answer")
    if not isinstance(answer, str):
        return None
    opener = answer.strip()
    if not 12 <= len(opener) <= 135 or "\n" in opener or "`" in opener:
        return None
    return opener + "\n\n"


def full_answer(row, arm, opening):
    answer = row.get("answer")
    if not isinstance(answer, str):
        return None
    if arm in ("TEXT", "PREFILL"):
        if answer.lstrip().startswith(opening.strip()):
            return None
        return opening + answer
    return answer


def grading(stages, cards, answers, service, pin_sha):
    PROBE.RUN = ENGINE.RUN = RUN
    PROBE.OUT = ENGINE.OUT = PRIVATE
    ENGINE.CAP = {track: 4 * len(cards) for track in stages}
    identity = {"experiment_sha256": pin_sha, "service_reference_sha256": service}
    outputs = {}
    for track in stages:
        representatives = {}
        wires = {key: data.judge_wire_for(cards[key[0]]["judges"][track], answer)
                 for key, answer in answers.items()}
        for key, wire in wires.items():
            representatives.setdefault(sha(wire), key)
        roster = {key: wires[key] for key in representatives.values()}
        path = PRIVATE / (track + "_ARCHIVE.json")
        if not path.exists():
            found = CROSSOVER["find_matching_service"](roster, service)
            freeze(path, [[*key, row] for key, row in found.items()])
        reused = {(uid, arm): row for uid, arm, row in read(path)}
        if any(sha(roster[key]) != row["request_sha256"] for key, row in reused.items()):
            raise ValueError("Score-reuse request drift")
        fresh = {key: wire for key, wire in roster.items() if key not in reused}
        outcomes = reused | (ENGINE.stage(track, fresh, identity, True, []) if fresh else {})
        outputs[track] = {key: CROSSOVER["score"](
            outcomes[representatives[sha(wire)]], cards[key[0]]["positions"], track)
            for key, wire in wires.items()}
    return outputs


def run(pin, score):
    cards = pin["cards"]
    pin_sha = sha(pin)
    with runner_lock(RUN / "runner.lock"):
        task_hash = {uid: sha(anchor_request(card)) for uid, card in cards.items()}
        shared = {(task_hash[uid], "ANCHOR"): anchor_request(card) for uid, card in cards.items()}
        opening = {k[0]: anchor_text(r) for k, r in sample("Anchor", shared, pin_sha).items()}
        jobs = {(uid, arm): final_wire(card, arm, opening[task_hash[uid]])
                for uid, card in cards.items() for arm in ARMS
                if arm == "NATIVE" or opening[task_hash[uid]]}
        replies = sample("Writers", jobs, pin_sha)
        texts = {key: answer for key, row in replies.items()
                 if (answer := full_answer(row, key[1], opening[task_hash[key[0]]])) is not None}
        freeze(PRIVATE / "ACTOR_SETTLED.json", [
            [*key, row, texts.get(key)] for key, row in replies.items()])
        print(canonical({"actors": Counter(r["status"] for r in replies.values()), "usable": len(texts)}))
        if not score:
            return
        scores = grading(TRACKS, cards, texts, pin["service"], pin_sha)
        freeze(PRIVATE / "SETTLED.json", [{
            "uid": uid, "group": card["group"], "stratum": card["stratum"], "positions": card["positions"],
            "arms": {arm: {track: scores[track].get((uid, arm)) for track in TRACKS} for arm in ARMS},
            "archive": {track: CROSSOVER["score"]({"status": "OK", "answer": card["reference"]["raw"][track]},
                                                card["positions"], track) for track in TRACKS},
        } for uid, card in cards.items()])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "actor", "run"))
    args = cli.parse_args()
    if args.mode == "freeze":
        pin = plan()
        freeze(PRIVATE / "FROZEN.json", pin)
        print(canonical({"sha": sha(pin), "tasks": len(pin["cards"]),
                         "strata": Counter(r["stratum"] for r in pin["cards"].values())}))
    else:
        pin = read(PRIVATE / "FROZEN.json")
        if any(sha((HERE / f).read_bytes()) != digest for f, digest in pin["code"].items()):
            raise ValueError("Pilot implementation changed after freeze")
        run(pin, score=args.mode == "run")


if __name__ == "__main__":
    main()
