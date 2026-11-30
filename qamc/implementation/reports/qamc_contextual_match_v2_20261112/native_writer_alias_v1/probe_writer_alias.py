"""Check a different writer on existing verified Figure 17 development requests."""

import argparse
from collections import Counter
import json
from pathlib import Path
from value_alias_support import data, PROBE, ENGINE, CROSSOVER
from qamc.common import canonical, sha

HERE = Path(__file__).resolve().parent
RUN = data.ROOT / HERE.name
PRIVATE = RUN / "private"
ALIAS = "gpt-6.1-sol"
CANARY = "explicit/129"
TARGET = {CANARY, "implicit/070", "implicit/142"}
TRACKS = (data.DETAILED, data.FIGURE14)


def prepare():
    service = PROBE.read_reference()[1]
    pool, _ = data.rpe_cards(service)
    cards = [row for row in pool if "/".join(row["uid"].split("/")[-2:]) in TARGET]
    if len(cards) != 3 or len({r["group"] for r in cards}) != 2:
        raise ValueError("expected frozen trio and two roots")
    seen = {r["group"] for r in cards}
    for stratum in ("A", "B", "C"):
        found = min((r for r in pool if r["stratum"] == stratum and r["group"] not in seen),
                    key=lambda r: sha([HERE.name, r["uid"]]))
        cards.append(found)
        seen.add(found["group"])
    pin = {"service": service, "cards": {r["uid"]: r for r in cards}, "alias": ALIAS,
           "code": {f: sha((HERE / f).read_bytes()) for f in
                    ("probe_writer_alias.py", "value_alias_support.py", "PROTOCOL.md", "run.sh")}}
    return pin


def execute(pin):
    cards = pin["cards"]
    with PROBE.runner_lock(RUN / "runner.lock"):
        PROBE.freeze(PRIVATE / "FROZEN.json", pin)
        ENGINE.RUN = PROBE.RUN = RUN
        ENGINE.OUT = PROBE.OUT = PRIVATE
        ENGINE.CAP = {"Canary": 1, "Writers": 5, **{k: 6 for k in TRACKS}}
        ident = {"experiment_sha256": sha(pin), "service_reference_sha256": pin["service"]}
        ledger = []
        canary, = [u for u in cards if u.endswith(CANARY)]
        actors = {(u, "ALT"): dict(r["writer"], model=ALIAS) for u, r in cards.items()}

        def stage(name, jobs):
            if not jobs:
                return {}
            archive = PRIVATE / f"{name}_ARCHIVE.json"
            if not archive.exists():
                saved = CROSSOVER["find_matching_service"](jobs, pin["service"])
                PROBE.freeze(archive, [[*key, value] for key, value in saved.items()])
            cached = {}
            for uid, arm, response in data.READ(archive):
                if response["request_sha256"] != sha(jobs[uid, arm]):
                    raise ValueError("saved request mismatch")
                cached[uid, arm] = response
            missing = {k: w for k, w in jobs.items() if k not in cached}
            return cached | (ENGINE.stage(name, missing, ident, True, ledger) if missing else {})

        first = stage("Canary", {(canary, "ALT"): actors[canary, "ALT"]})
        outputs = dict(first)
        if first[canary, "ALT"]["status"] == "OK" and first[canary, "ALT"].get("answer"):
            outputs.update(stage("Writers", {k: w for k, w in actors.items() if k not in first}))
        grades = {track: stage(track, {
            k: data.judge_wire_for(cards[k[0]]["judges"][track], reply["answer"])
            for k, reply in outputs.items() if reply["status"] == "OK" and reply.get("answer")
        }) for track in TRACKS}
        rows = []
        for key, wire in actors.items():
            uid = key[0]
            card = cards[uid]
            reply = outputs.get(key, {"status": "UNISSUED"})
            rows.append(dict(uid=uid, group=card["group"], stratum=card["stratum"],
                             positions=card["positions"], reference_sha256=sha(card["writer"]),
                             candidate_request_sha256=sha(wire), writer_status=reply["status"],
                             answer=reply.get("answer"),
                             reference={track: CROSSOVER["score"](
                                 {"status": "OK", "answer": card["reference"]["raw"][track]},
                                 card["positions"], track) for track in TRACKS},
                             candidate={track: CROSSOVER["score"](row[key], card["positions"], track)
                                        for track, row in grades.items() if key in row}))
        PROBE.freeze(PRIVATE / "SETTLED.json", rows)
        records = [data.READ(f) for f in RUN.glob("*/visible/*/record.json")]
        print(canonical({"statuses": Counter(r["writer_status"] for r in rows),
                         "physical_statuses": Counter(r["status"] for r in records),
                         "reported_tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in records),
                         "missing_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in records)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("preflight", "run"))
    args = parser.parse_args()
    pin = prepare()
    if args.mode == "preflight":
        print(canonical({"pin": sha(pin), "cases": {u: c["stratum"] for u, c in pin["cards"].items()}}))
    else:
        PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
        execute(pin)
