import json
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.name
NOTE = """When a record states an applicable exclusion or required condition, apply it to every option you recommend for the affected person or decision, including fallback suggestions. Omit options that violate it. If a record only describes a taste, allow other reasonable choices. Keep another person's options open unless the condition also applies to them. Answer the current request directly."""
ARMS = ("ORDINARY", "SCOPE")


def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    reports = repo / "reports" / BASE
    bridge = run_path(str(reports / "rpe_single_endpoint_bridge_v1/run_bridge.py"))
    cases = bridge["frozen_manifest"]()
    rubrics, rubric_hash = bridge["author_contract"]()
    old = reports / "paper_baseline_validation_156_v1/RESULT_ROWS.json"
    jobs = {}
    for row in read(old):
        uid = row["uid"]
        if uid not in cases or row["method"] != bridge["FULL"]:
            continue
        control = row["actor_request"]
        treatment = deepcopy(control)
        treatment["messages"][0]["content"] += "\n\n" + NOTE
        jobs[uid, "ORDINARY"] = control
        jobs[uid, "SCOPE"] = treatment
    assert len(jobs) == 48
    dest = repo / "runs" / BASE / HERE.name
    private = dest / "private"
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    probe = RANK["PROBE"]
    pin = dict(service=read_reference()[1], limits={"Writer":48, "Detail":48}, rubrics=rubric_hash,
               requests=sorted([*key,sha(v)] for key,v in jobs.items()),
               protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    with probe.runner_lock(dest / "runner.lock"):
        probe.freeze(private / "FROZEN.json",pin)
        if (private / "SETTLED.json").exists():
            return
        cls = run_path(str(reports / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest, PRIVATE=private)
        engine = cls(pin)
        answers = engine.stage("Writer",jobs)
        refs = {u:read(repo/c["evaluation_path"]) for u,c in cases.items()}
        grades = {k:bridge["score_wire"](rubrics,refs[k[0]],r["answer"]) for k,r in answers.items() if r["status"]=="OK"}
        judges = engine.stage("Detail",grades,score=True)
        rows=[]
        for key,ans in answers.items():
            u,arm=key
            judge=judges.get(key)
            score=None
            status=ans["status"] if judge is None else judge["status"]
            if judge and status=="OK":
                try:
                    score=bridge["parse_score"](parse_object(judge["answer"]))
                except (ValueError,KeyError,TypeError):
                    status="INVALID_SCORE"
            rows.append(dict(uid=u,arm=arm,role=bridge["LABELS"][refs[u]["intent_type"]],status=status,score=score,
                             answer=ans.get("answer")))
        probe.freeze(private/"SETTLED.json",dict(rows=rows,ledger=engine.ledger,stats=engine.stats))


if __name__=="__main__":
    run(Path(sys.argv[1]))
