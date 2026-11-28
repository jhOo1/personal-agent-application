"""Compare normal revision to a program that commits conditional branches."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from compiler import render

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
old = run_path(str(BASE / "protected_clause_exposure_v1/trial.py"))
archive, engine, probe, sha, read = (old[key] for key in ("archive", "engine", "probe", "sha", "read"))
RUN = old["RUN"].with_name(HERE.name)
PRIVATE = RUN / "private"
ARMS = ("FREE", "COMPILED")
ROOTS = (
    "implicit/094", "explicit/116", "implicit/115",
    "46dca8c0", "43a1728d",
    "3776469a", "dbcf603f", "125d165e", "40a9b964",
)
CONTRACT = """Answer the current task in its requested language and format, using only supported
facts, applicable preferences and constraints. Inspect the archived draft for one important,
correctable main decision or commitment. Preserve correct unrelated content and delivery. A
private preference cannot impose a rule on other participants. If an applicable hard requirement
conflicts with the draft, choose a workable alternative. If a necessary precondition is not
verified, say what to check and make the actual action depend on the check. Offer a workable
alternative if the check fails or cannot be completed. Do not invent world facts or availability."""
MODES = {
    "FREE": """Return only a complete final answer. If the draft has no important problem, keep it
verbatim. Otherwise revise it directly using the most useful grounded correction.""",
    "COMPILED": """Return JSON only. If no important issue can be corrected in one existing decision
block, return {"mode":"KEEP"}. Otherwise replace one exact uniquely located complete line or
sequence of whole lines in the draft. Copy it verbatim into block; do not include extra boundary
newlines. Provide one or two exact evidence citations with source_id from source_evidence or QUERY.
If the current choice conflicts with a known applicable requirement, return
{"mode":"REPLACE","block":"exact","evidence":[{"source_id":"id","quote":"exact"}],
 "fallback":"actual standalone alternate course of action"}.
If an essential compatibility condition is genuinely unresolved, return
{"mode":"VERIFY","block":"exact","evidence":[{"source_id":"id","quote":"exact"}],
 "condition":"specific fact that must be true","verification":"how to establish the fact",
 "on_pass":"actual action permitted only if confirmed","fallback":"different viable action otherwise"}.
Each authored action or condition is one line. The program renders the check and both branches.
Use actual actions, not discussions of personalization. Avoid conditions for style, optional
preferences or details that do not affect feasibility. Do not name sensitive personal details unless
needed for the requested recipient. If no viable fallback can be written, return KEEP.""",
}

def body(prompt, packet):
    wire = archive.body(prompt, packet, 8192)
    old["validate_public_request"](wire)
    return wire


def prepare():
    saved = read(BASE / "transactional_reassembly_v1/FROZEN.json")
    if not saved["exposed_development_only"]:
        raise ValueError("Expected exposed-only input")
    cards = {}
    for key in ROOTS:
        row, = [r for r in saved["rows"] if key in r["uid"]]
        if sha(row["base_answer"]) != row["baseline_answer_sha256"]:
            raise ValueError("Archived draft digest mismatch")
        cards[row["uid"]] = row
    if len(cards) != len(ROOTS) or len({row["group"] for row in cards.values()}) != len(ROOTS):
        raise ValueError("Duplicate source group")
    packets = {
        uid: {key: row["packet"][key] for key in ("task", "source_evidence")} | {"draft": row["base_answer"]}
        for uid, row in cards.items()
    }
    jobs = {(uid, arm): body(CONTRACT + "\n" + MODES[arm], packet)
            for uid, packet in packets.items() for arm in ARMS}
    pin = {"archive": sha(saved), "code": sha(Path(__file__).read_bytes()),
           "compiler": sha((HERE / "compiler.py").read_bytes()),
           "protocol": sha((HERE / "PROTOCOL.md").read_bytes()), "service": probe.read_reference()[1],
           "requests": [[uid, arm, sha(wire)] for (uid, arm), wire in jobs.items()]}
    return cards, packets, jobs, pin


def run(cards, packets, jobs, pin):
    probe.RUN, probe.OUT, engine.OUT = RUN, PRIVATE, PRIVATE
    engine.CAP = {"GuardedActor": 18, engine.RPE: 6, "BenchAttrs": 24, "PersistNative": 8}
    ledger, rows = [], []
    identity = {"experiment_sha256": sha(pin), "service_reference_sha256": pin["service"]}
    with probe.runner_lock(RUN / "runner.lock"):
        if (PRIVATE / "SETTLED.json").exists():
            raise ValueError("Experiment already settled")

        def stage(name, requests, cache=None):
            return engine.stage(name, requests, identity, True, ledger, cache) if requests else {}

        for (uid, arm), receipt in stage("GuardedActor", jobs).items():
            card, packet = cards[uid], packets[uid]
            status = receipt["status"]
            disposition, answer = status, None
            if status == "OK":
                if arm == "FREE":
                    answer = receipt["answer"].strip()
                    disposition = "ANSWER" if answer != packet["draft"] else "KEEP"
                else:
                    try:
                        answer, disposition = render(old["parse_object"](receipt["answer"]), packet)
                    except (ValueError, TypeError, KeyError):
                        disposition = "INVALID_COMMAND"
            row = {key: card[key] for key in ("uid", "benchmark", "group", "stratum")}
            row.update(method=arm, actor_status="OK" if answer else "MISSING",
                       disposition=disposition, sources=packet["source_evidence"],
                       answer=answer, score=None, score_flags=None)
            if answer is not None and sha(answer) == card["baseline_answer_sha256"]:
                row.update(score=card["base_score"], score_flags=card["base_flags"])
            rows.append(row)
        unique = {}
        for row in rows:
            unique.setdefault((row["uid"], row["answer"]), row)
        old["grading"](list(unique.values()), stage)
        for row in rows:
            backing = unique[row["uid"], row["answer"]]
            for key in ("score", "score_flags", "judge"):
                row[key] = backing.get(key)
        probe.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "ledger": ledger})


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    action = cli.parse_args().action
    cards, packets, jobs, pin = prepare()
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    if action == "freeze":
        probe.freeze(PRIVATE / "FREEZE.json", pin)
        print(json.dumps(dict(roots=Counter(row["benchmark"] for row in cards.values()), generations=len(jobs))))
    elif read(PRIVATE / "FREEZE.json") == pin:
        run(cards, packets, jobs, pin)
    else:
        raise ValueError("Frozen experiment inputs differ")


if __name__ == "__main__":
    main()
