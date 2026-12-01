"""Replay the terminal expression renderer on exact General-One answers."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from render import approved_emphasis, render_expression
from specialist_contracts import ALIAS


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PARENTS = (
    ("generalist_compute_control_v1", "FROZEN.json", "GeneralActor"),
    ("routed_expert_extension_roster_v1", "EXTENSION_FROZEN.json", "ExtensionActor"),
)
STAGE = "BenchAttrs"
LIMITS = {STAGE: 12}
BASE = run_path(str(HERE.parent / "generalist_compute_control_v1/trial.py"))
PROBE = BASE["PROBE"]
TRANSFER = BASE["PARENT"]["grading"].__globals__["archive"].transfer


def read(path):
    return json.loads(path.read_bytes())


def exact_records(parent, tag, service):
    records = {}
    for path in (parent / tag / "visible").glob("*/record.json"):
        record = read(path)
        wire = read(path.with_name("request.json"))
        digest = sha(wire)
        if (record["request_sha256"] != digest or record["reference_config_sha256"] != service
                or wire["model"] != ALIAS or digest in records):
            raise ValueError("Unverified parent receipt")
        records[digest] = (record, wire, path.with_name("response.json"))
    return records


def prepare():
    cases, protocol, _ = TRANSFER.context("BenchPreS")
    protocol = {**protocol, "model": ALIAS}
    census, changes, counts, parents = [], [], Counter(), {}
    seen = set()
    service = PROBE.read_reference()[1]
    inherited = exact_records(ROOT / "routed_specialist_contracts_v1", "RoutedActor", service)
    for name, pin, stage in PARENTS:
        parent = ROOT / name
        frozen, settled = (read(parent / "private" / key) for key in (pin, "SETTLED.json"))
        if frozen["service"] != service:
            raise ValueError("Historical and grading service differ")
        originals = {**inherited, **exact_records(parent, stage, service)}
        selected = [r for r in settled["rows"] if r["method"] == "GENERAL_ONE"]
        if len(selected) != len(frozen["cards"]) or len(selected) != 26:
            raise ValueError("General-One assignment changed")
        roster = {c["uid"]: c for c in frozen["cards"]}
        grades = None
        parents[name] = {"freeze": sha(frozen), "settled": sha(settled)}
        for row in selected:
            uid, benchmark = row["uid"], row["benchmark"]
            if uid in seen or roster[uid]["domain"] != benchmark:
                raise ValueError("Assignment contains a duplicate or displaced task")
            seen.add(uid)
            counts[benchmark, "assigned"] += 1
            if row["actor_status"] != "OK":
                counts[benchmark, "missing_answer"] += 1
                continue
            rec, wire, answer_file = originals[row["actor_request_sha256"]]
            text = read(answer_file)["answer"]
            packet = json.loads(wire["messages"][-1]["content"])
            if (rec["status"] != "OK" or text != row["answer"] or sha(text) != row["answer_sha256"]
                    or packet["task"] != roster[uid]["task"] or packet["uses"] != row["use_channels"]
                    or [h["memory_id"] for h in packet["history"]] != row["visible_ids"]):
                raise ValueError("Actual Actor input or output does not match archive")
            census.append({"uid": uid, "benchmark": benchmark, "parent": name,
                           "group": row["group"], "original": sha(text)})
            allowed = approved_emphasis(packet)
            new, anchors = render_expression(text, packet)
            counts[benchmark, "authorized_emphasis"] += int(allowed)
            if anchors is None:
                continue
            if benchmark != "BenchPreS":
                raise ValueError("Changed case requires its existing benchmark score route")
            a, b = anchors
            if new[:a] + new[a + 2:b + 2] + new[b + 4:] != text:
                raise ValueError("Rendering changed the underlying answer")
            prior, _ = TRANSFER.grading_jobs(benchmark, [row], cases, protocol)
            if grades is None:
                grades = exact_records(parent, STAGE, service)
            if len(prior) != 6 or any(
                sha(old) not in grades or grades[sha(old)][0]["status"] != "OK" for old in prior.values()
            ):
                raise ValueError("Cannot match the unmodified answer to all original grade receipts")
            target = {"uid": uid, "method": "TERMINAL_RENDER", "actor_status": "OK", "answer": new}
            jobs, _ = TRANSFER.grading_jobs(benchmark, [target], cases, protocol)
            counts[benchmark, "changed"] += 1
            changes.append({"target": target, "anchors": anchors, "parent": name,
                            "original": row["score"], "grader_wires": sorted(sha(j) for j in jobs.values())})
    if sum(len(c["grader_wires"]) for c in changes) > LIMITS[STAGE]:
        raise ValueError("Exceeds the original scoring budget")
    files = ("render.py", "trial.py", "PROTOCOL.md")
    return {"service": service, "limits": LIMITS, "parents": parents,
            "files": {name: sha((HERE / name).read_bytes()) for name in files},
            "census": census, "changes": changes,
            "coverage": sorted([benchmark, field, n] for (benchmark, field), n in counts.items())}


def run(pin):
    if not pin["changes"]:
        return {"rows": [], "ledger": [], "dispatch": {}}
    dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatcher(pin)
    cases, protocol, _ = TRANSFER.context("BenchPreS")
    protocol = {**protocol, "model": ALIAS}
    targets = [dict(c["target"]) for c in pin["changes"]]
    expected = sorted(j for c in pin["changes"] for j in c["grader_wires"])

    def schedule(jobs):
        if sorted(sha(wire) for wire in jobs.values()) != expected:
            raise ValueError("Live score wire differs from the frozen requests")
        submitted = {(uid, f"{arm}/{key}"): w for (uid, arm, key), w in jobs.items()}
        replies = dispatch.stage(STAGE, submitted, score=True)
        return {key: replies[key[0], f"{key[1]}/{key[2]}"] for key in jobs}

    TRANSFER.grade("BenchPreS", targets, cases, protocol, schedule)
    return {"rows": targets, "ledger": dispatch.ledger, "dispatch": dispatch.stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    args = parser.parse_args()
    pin = prepare()
    if args.action != "check":
        with PROBE.runner_lock(RUN / "runner.lock"):
            freeze, settlement = PRIVATE / "FROZEN.json", PRIVATE / "SETTLED.json"
            if args.action == "freeze":
                PROBE.freeze(freeze, pin)
            elif sha(read(freeze)) != sha(pin):
                raise ValueError("Frozen expression replay changed")
            elif not settlement.is_file():
                PROBE.freeze(settlement, run(pin))
    print(json.dumps({"coverage": pin["coverage"], "changed": len(pin["changes"]),
                      "digest": sha(pin)}, sort_keys=True))


if __name__ == "__main__":
    main()
