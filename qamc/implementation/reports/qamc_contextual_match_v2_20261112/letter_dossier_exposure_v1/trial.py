import json
from pathlib import Path
from runpy import run_path
import sys

from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE=Path(__file__).resolve().parent
BASE=HERE.parent.name
def read(path):
    return json.loads(path.read_bytes())


def withdrawal_arms(full, user):
    # Leave query, present context, selected original preferences and guidance intact.
    # The raw dossier is the only information channel removed.
    reduced = {**full, "messages":[full["messages"][0], {**full["messages"][1],
               "content":json.dumps({**user, "fixed_facts":[]},ensure_ascii=False)}]}
    assert len(full["messages"]) == 2
    arms = [("FULL",full),("WITHDRAW",reduced)]
    return arms


def run(repo, study=HERE, make_arms=withdrawal_arms):
    root = repo / "runs" / BASE
    plan = read(root / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    roster = read(root / "des2gen_routed_expression_v1/private/FROZEN.json")["inventory"]
    cards = read(root / "common_writer_composition_v1/private/FROZEN.json")["cards"]
    groups = {}
    for uid, item in roster.items():
        assert cards[uid]["partition"] == "development" and cards[uid]["domain"] == "BenchPreS"
        groups.setdefault(item["group"], []).append(uid)
    targets = sorted(min(members, key=lambda u: sha(["dossier-exposure-v1", u])) for members in groups.values())
    cases = {c["uid"]:c for c in plan["cases"] if c["uid"] in targets}
    assert len(cases) == len(targets) == 8 and all(not c["independent_confirmation"] for c in cases.values())
    original = read(repo / "reports" / BASE / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
    gate = {r["uid"]:r for r in original if r["method"] == "GEPA_SELECTED_BOUNDS" and r["uid"] in cases}
    jobs = {}
    for i, u in enumerate(targets):
        full = gate[u]["actor_request"]
        assert full["model"] == "qwen3.8-flash" and sha(full) == gate[u]["actor_request_sha256"]
        user = json.loads(full["messages"][1]["content"])
        assert user["fixed_facts"] == cards[u]["task"]["facts"] and user["fixed_facts"]
        arms = make_arms(full, user)
        for name, wire in arms[::1 if i%2 else -1]:
            jobs[u,name] = wire
    dest = root / study.name
    private=dest/"private"
    private.mkdir(exist_ok=True,parents=True,mode=0o700)
    pin=dict(service=read_reference()[1],wires=sorted([*k,sha(w)] for k,w in jobs.items()),
             limits={"Writer":len(jobs),"BenchAttrs":6*len(jobs)},protocol=sha((study/"PROTOCOL.md").read_bytes()))
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        cls=run_path(str(repo/"reports"/BASE/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=cls(pin)
        replies=dispatch.stage("Writer",jobs)
        rows=[dict(uid=u,method=k,answer=r.get("answer"),actor_status=r["status"],score=None,
                   actor_request_sha256=sha(jobs[u,k])) for (u,k),r in replies.items()]
        def grade(work):
            received=dispatch.stage("BenchAttrs",{(u,k+"/"+f):w for (u,k,f),w in work.items()},score=True)
            return {key:received[key[0],key[1]+"/"+key[2]] for key in work}
        TRANSFER.grade("BenchPreS",rows,cases,plan["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=dispatch.stats,ledger=dispatch.ledger))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
