"""Complete the Figure 14 x GPT cell on the frozen 18-task rubric crossover."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import json
import sqlite3
import sys
import re

from wide_inventory import RANK
from qamc.common import sha, parse_object
from qamc.transport_helpers import read_reference

HERE=Path(__file__).resolve().parent
SLOT="QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1"


def run(repo):
    root=repo/"runs"/HERE.parent.name
    read=RANK["PROBE"].read
    render=run_path(str(repo/"reports"/HERE.parent.name/"b2_rpe_author_aggregate_v1/replay.py"))["render"]
    pin=read(root/"b2_direct_packet_v1/private/FROZEN.json")
    service=read_reference()[1]
    assert pin["service"]==service
    cards=pin["cards"]
    jobs={}
    for path in sorted((root/"qamc_released_rubric_anchor_v1/Detailed/visible").glob("*/record.json")):
        rec=read(path)
        u,arm=(rec["unit"][k] for k in ("root_id","method"))
        c=cards[u]
        wire=read(path.with_name("request.json"))
        assert sha(wire)==rec["request_sha256"] and rec["reference_config_sha256"]==service
        left,right=c["score_frames"]["DetailedJudge"]["messages"][1]["content"].split(SLOT)
        body=wire["messages"][1]["content"]
        assert body.startswith(left) and body.endswith(right)
        answer=body[len(left):len(body)-len(right)]
        assert answer and dict(render(c["score_frames"]["DetailedJudge"],answer),model="gpt-4.1",temperature=0)==wire
        jobs[u,arm]=dict(render(c["score_frames"]["Figure14Judge"],answer),model="gpt-4.1",temperature=0)
    assert len(jobs)==36 and {c for _,c in jobs}=={"anchor","rp"}
    required={sha(w):w for w in jobs.values()}
    known={}
    for bank in ("rpe_figure14_grouped_bridge_v1","rpeval_figure14_judge_v1","qamc_p_fixed_writer_history_v1_independent",
                 "qamc_p_fixed_writer_history_v1","external_gpt41_candidate_v1","admission_rp_reference_v1"):
        for db in sorted((root/bank).glob("*/samples.sqlite")):
            with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as con:
                sql="select unit_key,request_sha from samples where request_sha in ("+",".join("?" for _ in required)+")"
                for key,digest in con.execute(sql,list(required)):
                    folder=db.parent/"visible"/key
                    rec=read(folder/"record.json")
                    if rec["reference_config_sha256"]!=service:
                        continue
                    assert read(folder/"request.json")==required[digest]
                    reply=dict(status=rec["status"],answer=read(folder/"response.json")["answer"] if rec["status"]=="OK" else None)
                    if digest in known and known[digest]!=reply:
                        raise ValueError("Conflicting archived grades")
                    known[digest]=reply
    dest=root/HERE.name
    private=dest/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    freeze=dict(service=service,requests=sha(sorted([*k,sha(w)] for k,w in jobs.items())),
                limits={"PaperJudge":len(required)-len(known)},archive=sha(known),protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",freeze)
        if not (private/"SETTLED.json").exists():
            cls=run_path(str(repo/"reports"/HERE.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
            cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
            dispatch=cls(freeze)
            fresh=dispatch.stage("PaperJudge",{k:w for k,w in jobs.items() if sha(w) not in known},score=True)
            for k,response in fresh.items():
                known[sha(jobs[k])]=response
            probe.freeze(private/"SETTLED.json",dict(rows=[[u,a,known[sha(w)]] for (u,a),w in jobs.items()],ledger=dispatch.ledger))
    return read(private/"SETTLED.json"),cards


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
