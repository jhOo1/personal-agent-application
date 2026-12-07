"""Recover exact delivered development answers on two motivating travel queries."""
import json
import re
import sqlite3
import sys
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from runpy import run_path

base=Path(__file__).resolve().parent.parent
with redirect_stdout(StringIO()):
    prev=run_path(str(base/"exposure_conditioned_expert_replay_v1/replay.py"))
league=prev["league"]
ev=prev["evidence"]
root=league["root"]
read=league["read"]
cards=league["cards"]
targets={u for u in league["paired_rows"] if any(x in cards[u]["task"]["query"] for x in ("青岛看海","海南过春节"))}
original=Path(sys.argv[1]).resolve()/"reports"/base.name
rp=run_path(str(original/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](targets)
ma={r["uid"]:r for r in read(root/"b2_rpe_released_memadapter_v1/private/SETTLED.json")["rows"] if r["method"]=="RELEASED_MEMADAPTER"}
from subprocess import run, PIPE
launcher=original/"b2_fixed_answer_siblings_v1/run.sh"
command=launcher.read_text().replace('script="$1/compare.py"', 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
command=command.replace('-B "$script"', '-B -c "import runpy,sys; runpy.run_path(sys.argv[1])" "$script"')
empty=json.loads(run(["bash","-c",command,str(launcher)],check=True,stdout=PIPE,text=True).stdout)
folders=("dominant_packet_contrast_v1","dominant_packet_remainder_v1","dominant_source_rescue_v1","admitted_writer_factor_v1","diet_habit_action_expert_v1","admitted_plan_ablation_v1","cold_specialist_completion_v1","cold_specialist_bypass_v1")
out=[]
paired={}
for u in sorted(targets):
    card=cards[u]
    pair=league["paired_rows"][u]
    digest=ev["setup"]["terminal"][u][1]
    answers=set()
    if u in empty and empty[u][0]==digest:
        answers.add(empty[u][1])
    for folder in folders:
        for db in (root/folder).glob("*Writer*/samples.sqlite"):
            with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as con:
                sql="select response_json from samples where request_sha=? and json_extract(unit_json,'$.root_id')=? and status='COMPLETE'"
                for response, in con.execute(sql,(digest,u)):
                    if response:
                        answers.add(json.loads(response)["answer"])
    labels,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    texts=[s["text"] for s in card["sources"]]
    assert len(texts)==len(labels)
    item=dict(query=card["task"]["query"],labels=labels,exposure=ev["writer_state"][u][1],scores=pair,
              recovered=len(answers))
    if len(answers)==1:
        cand,=answers
        if "青岛看海" in card["task"]["query"]:
            winners=[m for m in ("rp","memadapter") if min(a-b for a,b in zip(pair[m],pair["integrated"]))>0]
            if winners:
                assert len(winners)==1
                method=winners[0]
                alt=rp[u]["answer"] if method=="rp" else ma[u]["answer"]
                if method=="memadapter":
                    record=ma[u]
                    assert league["rescue"]["p"]["sha"](alt)==record["answer_sha256"]
                    scores=record["scores"]
                    assert [scores["DetailedJudge"]["match"]["matched"],scores["Figure14Judge"]["matched"]]==list(pair[method])
                paired[u]=(cand,alt,method,pair)
        if "--private" in sys.argv:
            print(json.dumps(dict(**item,sources=texts,candidate=cand,rp=rp[u]["answer"],ma=ma[u]["answer"]),ensure_ascii=False),file=sys.stderr)
    out.append(dict(positions=len(labels),recovered=len(answers),scores=pair))
print(json.dumps(out,indent=2))

if "--exchange" in sys.argv:
    assert len(paired)==2
    payload=dict(paired=paired,cards={u:cards[u] for u in paired})
    print("EXCHANGE="+json.dumps(payload))
