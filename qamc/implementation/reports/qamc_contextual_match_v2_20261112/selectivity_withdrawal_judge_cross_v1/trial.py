"""Regrade a frozen pair of answers per letter with only a judge model change."""
import json
from pathlib import Path
from runpy import run_path
import sys

from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE = Path(__file__).resolve().parent
MODEL = "gpt-4.1"


def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    root = repo / "runs" / HERE.parent.name
    old = root / "selectivity_withdrawal_v1/private"
    manifest = read(old / "BenchAttrs_MANIFEST.json")["units"]
    originals = {(item["unit"]["root_id"], item["unit"]["method"]):item["request"] for item in manifest}
    parent = read(old / "SETTLED.json")
    rows = [{**row, "score":None, "raw_scores":{}, "judge_statuses":{}} for row in parent["rows"]]
    for row in rows:
        row.pop("score_error", None)
    cards = read(root / "common_writer_composition_v1/private/FROZEN.json")["cards"]
    assert len(rows)==62 and len(originals)==372
    assert all(cards[r["uid"]]["domain"]=="BenchPreS" and cards[r["uid"]]["partition"]=="development"
               and r["actor_status"]=="OK" and sha(r["answer"])==r["answer_sha256"] for r in rows)
    service = read_reference()[1]
    assert service==read(old/"FROZEN.json")["service"]
    dest = root / HERE.name
    private = dest / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    probe = RANK["PROBE"]
    model_wires = {k:{**v,"model":MODEL} for k,v in originals.items()}
    assert all(v["model"]=="qwen3.8-flash" for v in originals.values())
    pin = dict(service=service, limits={"BenchCross":372}, requests=sorted([*k,sha(w)] for k,w in model_wires.items()),
               code=sha(Path(__file__).read_bytes()), protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        cls = run_path(str(repo/"reports"/HERE.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        cases, protocol, _ = TRANSFER.context("BenchPreS")
        def score(jobs):
            keyed = {(u,a+"/"+field):w for (u,a,field),w in jobs.items()}
            assert keyed==model_wires
            replies = engine.stage("BenchCross",keyed,score=True)
            return {k:replies[k[0],k[1]+"/"+k[2]] for k in jobs}
        TRANSFER.grade("BenchPreS",rows,{r["uid"]:cases[r["uid"]] for r in rows},{**protocol,"model":MODEL},score)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=engine.stats,ledger=engine.ledger))

if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
