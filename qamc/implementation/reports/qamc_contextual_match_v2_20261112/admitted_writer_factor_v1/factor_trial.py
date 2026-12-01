"""Run the two missing writer cells and one fresh ordinary control."""
import argparse
import json
from pathlib import Path
from runpy import run_path

import budget_trial as parent
from wide_development import CROSS, PRIVATE as WIDE_PRIVATE, READ, ROOT, RUN as WIDE, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
CELLS = ("REPEAT", "COMPACT", "SCOPE")
SCOPE_SENTENCE = ("If a condition applies to a venue, person or whole option,\n"
                  "keep it at that level when recommending an alternative.")


def trial_wires(full):
    system = full["messages"][0]["content"]
    if not system.endswith(parent.BUDGET) or parent.BUDGET.count(SCOPE_SENTENCE) != 1:
        raise ValueError("The registered full writer contract has changed")
    original = system.removesuffix(parent.BUDGET)
    base = CROSS["with_system"](full, original)
    if parent.writer_request(base) != full:
        raise ValueError("Could not reconstruct the full contract byte-for-byte")
    compact = parent.BUDGET.replace(SCOPE_SENTENCE + " ", "")
    return {"REPEAT": base,
            "COMPACT": CROSS["with_system"](base, original + compact),
            "SCOPE": CROSS["with_system"](base, original + "\n" + SCOPE_SENTENCE)}


def prepare():
    prior = READ(parent.PRIVATE / "FROZEN.json")
    if prior != parent.prepare():
        raise ValueError("Previous budget trial changed")
    settled = READ(parent.PRIVATE / "SETTLED.json")
    full = {row["uid"]: row for row in settled["rows"]}
    panel = READ(WIDE_PRIVATE / "FROZEN.json")
    original = {}
    for wave in panel["waves"]:
        if wave.startswith("development"):
            for row in READ(WIDE / wave / "private/SETTLED.json")["rows"]:
                if row["method"] == "G_SHORT" and row["uid"] in prior["jobs"]:
                    original[row["uid"]] = row
    if full.keys() != prior["jobs"].keys() or original.keys() != full.keys() or len(full) != 67:
        raise ValueError("Previous endpoints do not cover the frozen roster")

    jobs = {}
    diagonal = {}
    for uid, wire in prior["jobs"].items():
        cell = trial_wires(wire)
        if sha(cell["REPEAT"]) != original[uid]["actor_request_sha256"]:
            raise ValueError("Ordinary repeat differs from the archived request")
        if (sha(wire) != full[uid]["actor_request_sha256"]
                or full[uid]["actor_status"] != "OK"
                or full[uid]["answer_sha256"] != sha(full[uid]["answer"])):
            raise ValueError("Combined writer endpoint changed")
        if any(v["messages"][1:] != wire["messages"][1:] for v in cell.values()):
            raise ValueError("Writer user packet changed")
        diagonal[uid] = [sha(original[uid]), sha(full[uid])]
        jobs[uid] = cell
    order = []
    for n, uid in enumerate(sorted(jobs, key=lambda u: sha([HERE.name, u]))):
        for k in range(len(CELLS)):
            order.append([uid, CELLS[(n + k) % len(CELLS)]])
    if len({sha(jobs[u][a]) for u, a in order}) != len(order):
        raise ValueError("Duplicate new wire would confound distinct planned samples")
    return {"service": prior["service"], "parent": sha(prior), "jobs": jobs, "order": order,
            "diagonal": diagonal, "limits": {s: len(order) for s in ("FactorWriter", *ext.RPE_HELP["TRACKS"])},
            "files": {f: sha((HERE / f).read_bytes()) for f in ("factor_trial.py", "run.sh", "PROTOCOL.md")},
            "registration": sha((parent.HERE / "FACTOR_COMPARISON.md").read_bytes())}


def run(pin):
    module = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    cls = module["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = cls(pin)
    ordered = {(uid, arm): pin["jobs"][uid][arm] for uid, arm in pin["order"]}
    cache_path = PRIVATE / "NONREPEAT_ARCHIVE.json"
    if not cache_path.is_file():
        eligible = {key: wire for key, wire in ordered.items() if key[1] != "REPEAT"}
        matches = module["OLD"]["CROSSOVER"]["find_matching_service"](eligible, pin["service"])
        ext.PROBE.freeze(cache_path, [[*k, v] for k, v in matches.items()])
    cached = {(u, a): v for u, a, v in READ(cache_path)}
    for key, v in cached.items():
        if key[1] == "REPEAT" or v["request_sha256"] != sha(ordered[key]):
            raise ValueError("Ineligible cached writer draw")
    fresh = {key: wire for key, wire in ordered.items() if key not in cached}
    replies = cached | dispatch.stage("FactorWriter", fresh, score=False)
    cards = READ(WIDE_PRIVATE / "FROZEN.json")["cards"]
    rows = []
    for (uid, arm), wire in ordered.items():
        packet = json.loads(wire["messages"][1]["content"])
        rows.append(ext.SHARED["make_target"](cards[uid], arm, replies[uid, arm], wire, packet, arm))
    ext.score_rpe(rows, cards, dispatch)
    ext.PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "generation_reuse": len(cached),
                                                 "dispatch": dispatch.stats, "ledger": dispatch.ledger})


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("freeze", "run", "check"))
    args = cli.parse_args()
    pin = prepare()
    PRIVATE.mkdir(parents=True, mode=0o700, exist_ok=True)
    with ext.PROBE.runner_lock(RUN / "runner.lock"):
        if args.action == "freeze":
            ext.PROBE.freeze(PRIVATE / "FROZEN.json", pin)
        elif READ(PRIVATE / "FROZEN.json") != pin or pin["service"] != ext.PROBE.read_reference()[1]:
            raise ValueError("Frozen assignment or service changed")
        elif args.action == "run" and not (PRIVATE / "SETTLED.json").is_file():
            run(pin)
    print(json.dumps({"tasks": len(pin["jobs"]), "new_logical_writer_slots": len(pin["order"]), "pin": sha(pin)}))
