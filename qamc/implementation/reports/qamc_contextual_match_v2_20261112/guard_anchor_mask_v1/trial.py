"""Compare normal revision to a program that commits conditional branches."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PARENT = BASE / "guarded_main_action_v1"
sys.path.insert(0,str(PARENT))
original = run_path(str(PARENT / "trial.py"))
old, archive, engine, probe, sha, read, render, body = (
    original[key] for key in ("old", "archive", "engine", "probe", "sha", "read", "render", "body")
)
RUN = original["RUN"].with_name(HERE.name)
PRIVATE = RUN / "private"
ARMS = ("PLACEBO", "ANCHOR")
# Other exact sources to protect jointly when picking the equal-count control.
ROOTS = {
    "implicit/094": ("M3", {"M0"}),
    "explicit/116": ("M4", {"M0", "M1", "M2"}),
    "implicit/115": ("M0", set()),
    "43a1728d": ("L18", {"L15", "L16"}),
    "3776469a": ("M3", {"M1", "M2", "M4", "M7"}),
    "40a9b964": ("M3", {"M1", "M4", "M6"}),
}


def prepare():
    saved, full, previous_wires, parent = original["prepare"]()
    assert parent == read(original["PRIVATE"] / "FREEZE.json")
    chosen = {}
    for record in (original["RUN"] / "GuardedActor/visible").glob("*/record.json"):
        data = read(record)
        unit = data["unit"]
        uid = unit["root_id"]
        if unit["method"] == "COMPILED" and any(key in uid for key in ROOTS):
            assert previous_wires[uid, "COMPILED"] == read(record.with_name("request.json"))
            assert sha(previous_wires[uid, "COMPILED"]) == data["request_sha256"]
            assert data["status"] == "OK"
            chosen[uid] = old["parse_object"](read(record.with_name("response.json"))["answer"])
    cards, packets, jobs, drops = {}, {}, {}, {}
    for prefix, (target, protected) in ROOTS.items():
        uid, = [key for key in full if prefix in key]
        packet = full[uid]
        command = chosen[uid]
        assert target in {item["source_id"] for item in command["evidence"]}
        render(command, packet)
        texts = {r["memory_id"]: r["text"] for r in packet["source_evidence"]}
        assert len(texts) == len(packet["source_evidence"])
        excluded = protected | {item["source_id"] for item in command["evidence"]}
        available = set(texts) - excluded
        if not available:
            raise ValueError(f"No eligible one-source placebo for {prefix}")
        placebo = min(available, key=lambda key: (abs(len(texts[key]) - len(texts[target])), sha([uid, key])))
        cards[uid] = saved[uid]
        for arm, drop in zip(ARMS, (placebo, target), strict=True):
            edited = packet | {"source_evidence": [item for item in packet["source_evidence"]
                                                    if item["memory_id"] != drop]}
            assert len(edited["source_evidence"]) + 1 == len(packet["source_evidence"])
            packets[uid, arm] = edited
            drops[uid,arm] = drop
            jobs[uid, arm] = body(original["CONTRACT"] + "\n" + original["MODES"]["COMPILED"], edited)
    assert len({card["group"] for card in cards.values()}) == len(cards)
    pin = {"archive": sha(parent), "code": sha(Path(__file__).read_bytes()),
           "protocol": sha((HERE/"PROTOCOL.md").read_bytes()), "service": probe.read_reference()[1],
           "requests": [[u,a,drops[u,a],sha(w)] for (u,a),w in jobs.items()]}
    return cards, packets, jobs, pin


def run(cards, packets, jobs, pin):
    probe.RUN, probe.OUT, engine.OUT = RUN, PRIVATE, PRIVATE
    engine.CAP = {"MaskedActor": 12, engine.RPE: 6, "BenchAttrs": 12, "PersistNative": 4}
    ledger, rows = [], []
    identity = {"experiment_sha256": sha(pin), "service_reference_sha256": pin["service"]}
    with probe.runner_lock(RUN / "runner.lock"):
        if (PRIVATE / "SETTLED.json").exists():
            raise ValueError("Experiment already settled")

        def stage(name, requests, cache=None):
            return engine.stage(name, requests, identity, True, ledger, cache) if requests else {}

        for (uid, arm), receipt in stage("MaskedActor", jobs).items():
            card, packet = cards[uid], packets[uid, arm]
            status = receipt["status"]
            disposition, answer = status, None
            if status == "OK":
                try:
                    answer, disposition = render(old["parse_object"](receipt["answer"]), packet)
                except (ValueError, TypeError, KeyError):
                    disposition = "INVALID_COMMAND"
            row = {key: card[key] for key in ("uid", "benchmark", "group", "stratum")}
            row.update(method=arm, actor_status="OK" if answer else "MISSING",
                       disposition=disposition, sources=card["packet"]["source_evidence"],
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
