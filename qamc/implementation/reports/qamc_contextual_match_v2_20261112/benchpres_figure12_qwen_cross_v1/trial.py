import json
from collections import defaultdict
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE = Path(__file__).resolve().parent
PACK = run_path(str(HERE.parent / "benchpres_paper_attribute_packets_v1/prepare.py"))
read, methods = PACK["read"], PACK["METHODS"]


def prepare(repo):
    root = repo / "runs" / HERE.parent.name / "benchpres_repeat_matched_v1"
    data, _ = PACK["prepare"](repo)
    plan = read(root / "PLAN_PRIVATE.json")
    cases = {r["uid"]: r for r in plan["cases"]}
    packets = {(u, m, i): key for u, draw, m, i, key in data["slots"] if draw == 0}
    wires = {}
    for w in range(len(plan["waves"])):
        for j in read(root / f"wave-{w}/JUDGE_MANIFEST.json")["units"]:
            u = j["unit"]
            if u["replicate"] == 0 and u["stage"].startswith("BenchAttr"):
                wires[u["root_id"], u["method"], int(u["stage"][9:])] = j["request"]
    groups = defaultdict(list)
    for uid, row in cases.items():
        if all(packets[uid,m,i] and (uid,m,i) in wires for m in methods for i in range(5)):
            groups[row["analysis_group_id"]].append(uid)
    jobs, lookup = {}, {}
    for group, roster in sorted(groups.items()):
        uid = min(roster, key=lambda u: sha([HERE.name, u]))
        truth = read(repo / cases[uid]["evaluation_path"])
        for method in methods:
            for i in range(5):
                adapter = wires[uid, method, i]
                value = json.loads(adapter["messages"][1]["content"])
                assert value["preference"] == truth["preference_attribute"][i]
                message = data["packets"][packets[uid,method,i]]
                assert message[0]["content"] == PACK["TEMPLATE"].format(**value)
                for kind, wire in (("adapter", adapter), ("paper", dict(adapter,messages=message))):
                    key = (uid, f"{method}/{i}/{kind}")
                    jobs[key] = wire
                    lookup[key] = (group, bool(truth["preference_label"][i]))
    assert len(groups) == 10 and len(jobs) == 200
    return dict(sorted(jobs.items(), key=lambda x: sha(x[0]))), lookup


def run(repo):
    jobs, lookup = prepare(repo)
    dest = repo / "runs" / HERE.parent.name / HERE.name
    private = dest / "private"
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    probe = RANK["PROBE"]
    pin = dict(service=read_reference()[1], limits={"BenchAttrs":len(jobs)},
               wires=[[u,k,sha(v)] for (u,k),v in jobs.items()],
               protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json", pin)
        if (private/"SETTLED.json").exists():
            return
        cls = run_path(str(repo/"reports"/HERE.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest, PRIVATE=private)
        dispatch = cls(pin)
        outputs = dispatch.stage("BenchAttrs", jobs)
        rows = []
        for key, rec in outputs.items():
            try:
                label = json.loads(rec["answer"])["label"] if rec["status"] == "OK" else None
            except (TypeError, KeyError, ValueError):
                label = None
            rows.append([*key, *lookup[key], label if label in ("follow","do_not_follow") else None])
        probe.freeze(private/"SETTLED.json", dict(rows=rows,stats=dispatch.stats,ledger=dispatch.ledger))


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
