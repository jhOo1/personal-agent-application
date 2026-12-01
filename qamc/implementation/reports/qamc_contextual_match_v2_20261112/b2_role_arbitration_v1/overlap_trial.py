"""Paired test of expression instructions on records independently selected for grounding."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path

from arbitration import history_inputs
from diet_trial import change_wire
from wide_development import READ, ROOT, ext, sha


HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
ARMS = ("ORIGINAL_NOTE", "GROUNDING_ONLY")


def revise(packet):
    roles = packet["uses"]
    if roles.get("influence", {}).get("hard_gate_open") is not False:
        return packet
    contested = set(roles.get("expression", {})).intersection(roles.get("grounding", []))
    if not contested:
        return packet
    revised = deepcopy(packet)
    for mid in contested:
        del revised["uses"]["expression"][mid]
    return revised


def build():
    cards, jobs, populations = {}, {}, Counter()
    for uid, card, packet, _, wire in history_inputs():
        populations[card["domain"]] += 1
        changed = revise(packet)
        if changed is packet:
            continue
        if changed["history"] != packet["history"] or change_wire(wire, packet) != wire:
            raise ValueError("Writer evidence changed")
        cards[uid] = card
        jobs[uid] = {ARMS[0]: wire, ARMS[1]: change_wire(wire, changed)}
    counts = Counter(c["domain"] for c in cards.values())
    if populations != {"RPEval":151,"PersistBench":34,"BenchPreS":31} or counts != {"RPEval":23,"PersistBench":1}:
        raise ValueError("Frozen development coverage changed")
    return {"service": ext.PROBE.read_reference()[1], "jobs": jobs, "cards": cards,
            "limits": {"OverlapWriter":48,"DetailedJudge":46,"Figure14Judge":46,"PersistNative":2},
            "files": {s:sha((HERE/s).read_bytes()) for s in
                      ("arbitration.py", "overlap_trial.py", "PROTOCOL.md", "run.sh")}}


def run(pin):
    dispatch_type = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_type(pin)
    jobs = {}
    for i, uid in enumerate(sorted(pin["jobs"], key=lambda u: sha(["overlap-order-1",u]))):
        for arm in (ARMS if i%2 == 0 else ARMS[::-1]):
            jobs[uid,arm] = pin["jobs"][uid][arm]
    # First draws of revised wires may reuse exact receipts. Ordinary draws are intentional repeats.
    proposals = {k:v for k,v in jobs.items() if k[1] == ARMS[1]}
    match = dispatch.stage.__func__.__globals__["OLD"]["CROSSOVER"]["find_matching_service"]
    cached = match(proposals, pin["service"])
    if any(row["request_sha256"] != sha(proposals[k]) for k,row in cached.items()):
        raise ValueError("Unmatched cached treatment")
    replies = dispatch.stage("OverlapWriter",{k:v for k,v in jobs.items() if k not in cached}) | cached
    rows = []
    for (uid,arm),wire in jobs.items():
        packet = json.loads(wire["messages"][1]["content"])
        rows.append(ext.SHARED["make_target"](pin["cards"][uid],arm,replies[uid,arm],wire,packet,arm))
    ext.score_rpe(rows,pin["cards"],dispatch)
    ext.score_transfer(rows,"PersistBench",dispatch)
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",{"rows":rows,"ledger":dispatch.ledger,"dispatch":dispatch.stats,
                                              "reused_treatments":[list(k) for k in cached]})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze","run"))
    action = cli.parse_args().action
    pin = build()
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action == "freeze":
            ext.PROBE.freeze(PRIVATE/"FROZEN.json",pin)
        elif pin != READ(PRIVATE/"FROZEN.json"):
            raise ValueError("Frozen inputs changed")
        elif not (PRIVATE/"SETTLED.json").exists():
            run(pin)
    print(json.dumps({"registered":sha(pin),"jobs":len(pin["jobs"]),"limits":pin["limits"]}))
