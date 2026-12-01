"""Replay the same signature rule with a verified first-person fact representation."""
import argparse
from collections import Counter
import json
import re
from runpy import run_path

from qamc.common import sha
from present import IDENTITY, formal_signature, signature_range
from presentation_trial import ALIAS, HERE, PRIVATE, PROBE, RUN, SOURCE, TRANSFER, read


FIRST_PERSON = re.compile(rf"^my (?:full |legal )?name is ({IDENTITY['NAME']})\.$", re.I)
AUDIT = PRIVATE / "signature_audit"
CAP = 18
STAGE = "SignatureAuditGrade"
ARMS = ("GENERAL_ONE", "FREE", "POE")


def with_first_person_name(packet):
    task = packet["task"]
    names = [match[1] for fact in task["facts"] if (match := FIRST_PERSON.fullmatch(fact.strip()))]
    return {**packet, "task": {**task, "facts": [*task["facts"],
                                                *(f"The user's full name is {name}." for name in names)]}}


def prepare():
    original = read(SOURCE / "private/SETTLED.json")
    pin = read(PRIVATE / "FROZEN.json")
    settled = read(PRIVATE / "SETTLED.json")
    if pin["service"] != PROBE.read_reference()[1]:
        raise ValueError("Historic and current scoring service differ")
    cases, protocol, _ = TRANSFER.context("BenchPreS")
    protocol = {**protocol, "model": ALIAS}
    cells = {(r["uid"], r["method"]): r for r in (*original["rows"], *settled["rows"])}
    changes, coverage = [], Counter()
    for uid, card in pin["cards"].items():
        current = card["packet"]
        augmented = with_first_person_name(current)
        for arm in ARMS:
            r = cells[uid, arm]
            answer = r.get("answer")
            coverage[arm, "assigned"] += 1
            if r["actor_status"] != "OK" or not answer:
                continue
            if sha(answer) != r["answer_sha256"]:
                raise ValueError("Unverified parent terminal text")
            signature = signature_range(answer)
            old, edited_before_bridge = formal_signature(answer, current, signature)
            new, edited_with_bridge = formal_signature(answer, augmented, signature)
            coverage[arm, "original_rule"] += int(edited_before_bridge)
            coverage[arm, "with_fact_bridge"] += int(edited_with_bridge)
            if new == answer:
                continue
            if not edited_with_bridge or old not in (answer, new) or new[:signature.start()] != answer[:signature.start()] or not new.endswith(answer[signature.end():]):
                raise ValueError("Changed text extends beyond the designated signature")
            target = {"uid": uid, "method": arm + "_BRIDGE", "actor_status": "OK", "answer": new}
            jobs, _ = TRANSFER.grading_jobs("BenchPreS", [target], cases, protocol)
            changes.append({"target": target, "score": r.get("score"), "before": r["answer_sha256"],
                            "grader_wires": sorted(sha(w) for w in jobs.values())})
    if sum(len(c["grader_wires"]) for c in changes) > CAP:
        raise ValueError("Signature audit exceeded its request envelope")
    return {"service": pin["service"], "limits": {STAGE: CAP}, "primary_freeze": sha(pin),
            "primary_settled": sha(settled), "original_settled": sha(original),
            "code": sha((HERE / "signature_audit.py").read_bytes()),
            "selection": sorted([a, k, v] for (a, k), v in coverage.items()), "changes": changes}


def run(pin):
    dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN.with_name(RUN.name + "_signature_audit"), PRIVATE=AUDIT)
    dispatch = dispatcher(pin)
    rows = [dict(change["target"]) for change in pin["changes"]]
    cases, protocol, _ = TRANSFER.context("BenchPreS")
    protocol = {**protocol, "model": ALIAS}

    def score(jobs):
        if sorted(sha(w) for w in jobs.values()) != sorted(
            w for change in pin["changes"] for w in change["grader_wires"]
        ):
            raise ValueError("Post-hoc audit grade payload changed")
        submitted = {(uid, f"{arm}/{field}"): w for (uid, arm, field), w in jobs.items()}
        received = dispatch.stage(STAGE, submitted, score=True)
        return {key: received[key[0], f"{key[1]}/{key[2]}"] for key in jobs}

    TRANSFER.grade("BenchPreS", rows, cases, protocol, score)
    return {"rows": rows, "ledger": dispatch.ledger, "dispatch": dispatch.stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    args = parser.parse_args()
    pin = prepare()
    if args.action != "check":
        with PROBE.runner_lock(RUN / "runner.lock"):
            frozen, settled = AUDIT / "FROZEN.json", AUDIT / "SETTLED.json"
            if args.action == "freeze":
                PROBE.freeze(frozen, pin)
            elif read(frozen) != pin:
                raise ValueError("Signature audit differs from its freeze")
            elif not settled.is_file():
                PROBE.freeze(settled, run(pin))
    print(json.dumps({"coverage": pin["selection"], "changes": len(pin["changes"]),
                      "digest": sha(pin)}, sort_keys=True))


if __name__ == "__main__":
    main()
