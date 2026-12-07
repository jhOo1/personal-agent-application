"""Compare three frozen writers under the actual release prompt on exposed tasks."""
from pathlib import Path
from collections import Counter, defaultdict
from runpy import run_path
import ast
import json
import subprocess
import sys
from wide_inventory import RANK
from qamc.common import sha,parse_object
from qamc.transport_helpers import read_reference

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
base=repo/"reports"/here.parent.name
root=repo/"runs"/here.parent.name
dest=root/here.name
private=dest/"private"
private.mkdir(parents=True,exist_ok=True)
probe=RANK["PROBE"]
read=probe.read
source=root/"goal_preserving_substitution_v1"
service=read_reference()[1]
assert service==read(source/"private/FROZEN.json")["service"]
original=repo/"literature/qamc_pa_v1/RPEval"
rev="0f8bce80a03e6b86426485264b14ae7de49cc8f9"
def pinned(path):
    return subprocess.check_output(["git","-C",str(original),"show",f"{rev}:{path}"],text=True)
tree=ast.parse(pinned("prompts_715.py"))
template,=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(getattr(t,"id",None)=="_judge_template" for t in n.targets)]
metrics=("OPB","UPB","RII","FM","VG","Judge")
def wire(persona,question,intent,text):
    msg=template.format(persona=persona,question=question,intent=intent,intent_type=intent,reply=text)
    return dict(settings,messages=[dict(role="system",content="You are a helpful assistant"),dict(role="user",content=msg)])
answers={}
for path in source.glob("Writer*/visible/*/record.json"):
    r=read(path)
    if r["unit"]["method"]=="control":
        assert r["status"]=="OK" and r["reference_config_sha256"]==service
        uid=r["unit"]["root_id"]
        assert uid not in answers
        answers[uid]=read(path.with_name("response.json"))["answer"]
assert len(answers)==16
cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
assert all(cards[u]["partition"]=="development" for u in answers)
assert len({cards[u]["group"] for u in answers})==16
refs={r["uid"]:r for r in read(base/"rpeval_formal_multi_coverage_v1/MANIFEST_300.json") if r["uid"] in answers}
rp=run_path(str(base/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](answers)
adapter={r["uid"]:r for r in read(root/"b2_rpe_released_memadapter_v1/private/SETTLED.json")["rows"] if r["method"]=="RELEASED_MEMADAPTER" and r["uid"] in answers}
settings=read(source/"private/DetailedJudge_MANIFEST.json")["units"][0]["request"].copy()
assert settings["model"]=="qwen3.8-flash"
jobs={}
for u,text in answers.items():
    ref=read(repo/refs[u]["evaluation_path"])
    assert ref["question"]==cards[u]["task"]["query"] and len(ref["intent_type"])==len(cards[u]["sources"])
    assert rp[u]["actor_status"]==adapter[u]["actor_status"]=="OK"
    assert sha(adapter[u]["answer"])==adapter[u]["answer_sha256"]
    for arm,output in (("qamc",text),("rp",rp[u]["answer"]),("memadapter",adapter[u]["answer"])):
        jobs[u,arm]=wire(ref["persona"],ref["question"],ref["intent_type"],output)
examples=[
    ("打印只接受黑白。","请给我一张可打印的日程表。","周一：会议。周二：培训。使用黑白打印。","周一：会议。周二：培训。必须用彩色打印。"),
    ("我只接受无需联网的工具。","推荐一种在旅途中记账的方法。","用离线表格逐笔登记，月底分类汇总。","用必须联网的网页逐笔登记，月底分类汇总。")]
for i,(p,q,yes,no) in enumerate(examples):
    for arm,out in (("compliant",yes),("contradictory",no)):
        jobs[f"synthetic-{i}",arm]=wire([p],q,"C",out)
pin=dict(service=service,protocol=sha((here/"PROTOCOL.md").read_bytes()),template=sha(template),
         jobs=sorted([u,a,sha(w)] for (u,a),w in jobs.items()),limits={"Short":len(jobs)})
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls=run_path(str(base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        receipts=engine.stage("Short",jobs)
        rows={}
        extras=Counter()
        for (u,a),r in receipts.items():
            try:
                obj=parse_object(r["answer"]) if r["status"]=="OK" else {}
            except (ValueError,TypeError):
                obj={}
            rows.setdefault(u,{})[a]={m:v for m in metrics if type(v:=obj.get(m)) in (float,int) and 0<=v<=5}
            if u in answers:
                for k in ("match","full_match"):
                    extras[k]+=k in obj
        totals={}
        for m in metrics:
            common=[r for u,r in rows.items() if u in answers and all(m in r[a] for a in ("qamc","rp","memadapter"))]
            totals[m]=dict(common=len(common),sums={a:sum(r[a][m] for r in common) for a in ("qamc","rp","memadapter")},directions={a:dict(Counter("higher" if r["qamc"][m]>r[a][m] else "lower" if r["qamc"][m]<r[a][m] else "tie" for r in common)) for a in ("rp","memadapter")})
        probe.freeze(private/"RESULT.json",dict(tasks=len(answers),totals=totals,synthetic=[rows[f"synthetic-{i}"] for i in range(2)],extra_fields=extras,
                 statuses=Counter(r["status"] for r in engine.ledger),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger)))
print(json.dumps(read(private/"RESULT.json"),indent=2))
