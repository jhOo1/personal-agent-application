"""Compare isolated expression operations with their exact deletion control."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

import trial_expression_boundary as parent
from expression_boundary import writer_packet
from wide_development import CROSS, READ, ROOT, ext, sha, validate_online


HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
DROP = "DROP"
ISOLATED = "ISOLATED"


def build():
    original = READ(parent.PRIVATE / "FROZEN.json")
    selected = READ(parent.PRIVATE / "SELECTIONS.json")
    manifest = READ(parent.PRIVATE / "ExpressionActor_MANIFEST.json")
    if original["service"] != ext.PROBE.read_reference()[1] or original["cards"].keys() != selected.keys():
        raise ValueError("The parent assignment or service does not match")
    dispatched = {}
    for item in manifest["units"]:
        unit = item["unit"]
        if unit["method"] == ISOLATED:
            uid = unit["root_id"]
            if uid in dispatched:
                raise ValueError("Multiple parent isolated Actor requests")
            dispatched[uid] = item["request"]
    codes = original["code"]
    if (any(sha((parent.HERE / f).read_bytes()) != digest for f, digest in codes.items())
            or dispatched.keys() != {uid for uid, row in selected.items() if row["status"] == "OK"}):
        raise ValueError("The original execution contract or manifest changed")
    cards = {}
    reused = Counter()
    for uid, card in original["cards"].items():
        decision = selected[uid]
        if decision["status"] != "OK":
            reused[card["domain"], "SHARED_FALLBACK"] += 1
            continue
        operations = decision["operations"]
        reference = dispatched[uid]
        original_packet = writer_packet(card["packet"], operations, True)
        frozen_wire = card["wire"]
        sys_text = frozen_wire["messages"][0]["content"] + parent.SUFFIX
        if CROSS["with_system"](frozen_wire, sys_text, original_packet) != reference:
            raise ValueError("The comparison does not reproduce the actual isolated request")
        if not operations:
            reused[card["domain"], "BYTE_IDENTICAL"] += 1
            continue
        packet = writer_packet(card["packet"], [], True)
        if dict(original_packet, presentation=[]) != packet:
            raise ValueError("Expected an operation-list-only intervention")
        wire = CROSS["with_system"](frozen_wire, sys_text, packet)
        validate_online(card, wire)
        cards[uid] = {**card, "packet": packet, "wire": wire, "isolation_sha256": sha(reference)}
    dimensions = Counter(card["domain"] for card in cards.values())
    limits = {"DropActor": len(cards), "DetailedJudge": dimensions["RPEval"],
              "Figure14Judge": dimensions["RPEval"],
              "BenchAttrs": 12 * dimensions["BenchPreS"], "PersistNative": dimensions["PersistBench"]}
    return {"parent": sha(original), "selections": sha(selected), "manifest": sha(manifest),
            "service": original["service"], "cards": cards, "limits": limits,
            "reused": [[*key, count] for key, count in sorted(reused.items())],
            "code": {f: sha((HERE / f).read_bytes()) for f in
                     ("PROTOCOL.md", "test_expression_deletion.py", "run.sh")}}


def run(plan):
    dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatcher(plan)
    cards = plan["cards"]
    jobs = {(uid, DROP): card["wire"] for uid, card in cards.items()}
    replies = dispatch.stage("DropActor", jobs, score=True)
    targets = [ext.SHARED["make_target"](cards[uid], method, receipt, jobs[uid, method],
                                       cards[uid]["packet"], method)
               for (uid, method), receipt in replies.items()]
    ext.score_rpe(targets, cards, dispatch)
    for domain in ("BenchPreS", "PersistBench"):
        ext.score_transfer(targets, domain, dispatch)
    ext.PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": targets, "dispatch": dispatch.stats,
                                                "ledger": dispatch.ledger})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    args = parser.parse_args()
    pin = PRIVATE / "FROZEN.json"
    if args.action == "check":
        plan = build()
    else:
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with ext.PROBE.runner_lock(RUN / "runner.lock"):
            plan = build()
            if args.action == "freeze":
                ext.PROBE.freeze(pin, plan)
            elif plan != READ(pin):
                raise ValueError("The deletion control's frozen requests changed")
            elif not (PRIVATE / "SETTLED.json").exists():
                run(plan)
    print(json.dumps({"digest": sha(plan), "selected": Counter(c["domain"] for c in plan["cards"].values()),
                      "no_redispatch": plan["reused"], "physical_limit": sum(plan["limits"].values())},
                     sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
