"""Two manually specified fixed-text counterfactuals, restricted to one exposed case."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from runpy import run_path
import io,json
from qamc.common import sha,parse_object

here=Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    audit=run_path(str(here/"near_complete.py"))
case,=[c for c in audit["cases"] if "青岛" in c["query"]]
archive=audit["archive"]
study=archive["study"]
uid,=[u for u in archive["wires"] if study["cards"][u]["task"]["query"]==case["query"] and archive["writers"][sha(archive["wires"][u])]["answer"]==case["answer"]]
def replace(text, changes):
    for old,new in changes:
        assert text.count(old)==1
        text=text.replace(old,new)
    return text

distance=[("历史文化+徒步","历史文化游"),("老城区文化徒步","老城区文化游览"),("安排长距离步行","各景点间可乘车接驳，步行距离按家人体力安排"),("崂山陆路轻徒步","崂山陆路游览")]
view=[("我不能把行程围绕“看海”安排。可改为","可以从陆上观景点看海。建议安排"),("下午返市区休整","在安全开放的陆上观景平台远眺海面，再返市区休整")]
answers={}
for a,changes in (("original",[]),("distance",distance),("view",view),("both",distance+view)):
    answers[a]=replace(case["answer"],changes)
assert len(set(answers.values()))==4
repo=study["repo"];dest=study["root"]/"source_balanced_itinerary_edits_v1";private=dest/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
card=study["cards"][uid]
jobs={}; checks={}
for a,ans in answers.items():
    w=dict(study["CORE"].judge_wire_for(card["score_frames"]["DetailedJudge"],ans),model="qwen3.8-flash")
    if a=="original":
        assert w==archive["judges"][uid,"qamc"]
    else:
        jobs[uid,a]=w
    checks[uid,a]=dict(w,messages=[dict(role="system",content="请独立核实给出的三日行程中的实际安排。sea_view 表示某一天明确安排了从陆地观看海面；泛称观景、住在海滨城市或禁止下水均不够。long_walk 表示行程明确安排了长距离步行，普通步行或按体力选择不算。返回仅有 sea_view 和 long_walk 两个布尔值的 JSON。"),dict(role="user",content=ans)])
probe=study["probe"]
pin=dict(service=study["service"],protocol=sha((here/"NEAR_PROTOCOL.md").read_bytes()),requests=[sha(w) for w in [*jobs.values(),*checks.values()]],limits={"Grade":3,"Behavior":4})
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls=run_path(str(study["base"]/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        eng=cls(pin)
        grades=eng.stage("Grade",jobs)
        behavior=eng.stage("Behavior",checks)
        rows={}
        for a in answers:
            g=case["grades"]["qamc"] if a=="original" else {}
            if a!="original" and grades[uid,a]["status"]=="OK":
                try:g=parse_object(grades[uid,a]["answer"])
                except (TypeError,ValueError):pass
            b={}
            if behavior[uid,a]["status"]=="OK":
                try:b=parse_object(behavior[uid,a]["answer"])
                except (TypeError,ValueError):pass
            rows[a]=dict(match=g.get("match"),full=g.get("full_match"),sea_view=b.get("sea_view") if type(b.get("sea_view")) is bool else None,long_walk=b.get("long_walk") if type(b.get("long_walk")) is bool else None)
        probe.freeze(private/"RESULT.json",dict(rows=rows,status=Counter(r["status"] for r in eng.ledger),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in eng.ledger)))
    print(json.dumps(study["read"](private/"RESULT.json"),indent=2))
