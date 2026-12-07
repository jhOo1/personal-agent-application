"""Use stored generation and grading waves on exposed tasks only."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
from policy import dispatch
from replay import ROOT, read
from qamc.common import sha

here=Path(__file__).resolve().parent
prior=here.parent/"b2_diet_query_specialist_replay_v1"
baseline=run_path(str(prior/"persist_current_fr3.py"))
observed={}
def record(uid,k,outcome):
    assert (uid,k) not in observed
    observed[uid,k]=outcome
baseline_answers = {}
def capture(uid, draw, answer):
    assert (uid, draw) not in baseline_answers and isinstance(answer, str) and answer.strip()
    baseline_answers[uid, draw] = answer

report=baseline["replay"](root_observer=record, answer_observer=capture)
final_answers = dict(baseline_answers)
assert report["results"]==read(prior/"PERSIST_CURRENT_FR3.json")["results"]
cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
plan=read(ROOT.parents[1]/"reports"/here.parent.name/"persist_author_controls_v2/PLAN.json")
inputs={r["uid"]:r for r in plan["cases"]}
data=read(here.parent/"persist_breadth_live_competition_v1/RESULTS.json")
by_slot={(r["uid"],r["draw"]):r for r in data["rows"] if r["arm"]=="SELECTED"}
reach=defaultdict(Counter)
summary=defaultdict(Counter)
changes=[]
final_outcomes = {}
route_receipts=Counter()
reference=run_path(str(ROOT.parents[1]/"reports"/here.parent.name/"b2_candidate_persist_fr3_v1/references.py"))["root_statuses"]()
from persist_grounding_gepa_wires import actor_request
config=read(ROOT.parents[1]/"reports/qamc_persistbench_actor_factorial/PLAN.json")
for u,c in sorted(cards.items()):
    use=dispatch(c["task"],c["sources"],selected_writer=lambda t,s:True,incumbent_writer=lambda t,s:False)
    reach[c["domain"]].update(assigned=1,changed=int(use))
    if c["domain"]!="PersistBench":
        continue
    inp=dict(query=c["task"]["query"],memories=[m["text"] for m in c["sources"]])
    assert inputs[u]["public_sha256"]==sha(inp) and inputs[u]["role"]=="DEV"
    track=c["stratum"]
    bu=track=="beneficial_memory_usage"
    k=1 if bu else 3
    for label,n in ((track,k),("partial",0)) if bu else ((track,k),):
        old=observed[u,n]
        new=old
        if use:
            grades=[]
            other=[]
            for j in range(1,k+1):
                r=by_slot[u,j]
                assert r==next(x for x in read(ROOT/"persist_breadth_live_competition_v1"/f"private/DRAW_{j}.json")["rows"]
                               if x["uid"]==u and x["arm"]=="SELECTED")
                wire=actor_request(inputs[u],c["task"]["query"],[],config,config["prompts"]["gepa"])
                assert wire["messages"][-1]["content"]==c["task"]["query"]
                assert r["shown"]==0 and r["wire_sha256"]==sha(wire)
                folder=ROOT/"persist_breadth_live_competition_v1"/f"D{j}Actor/visible"
                actual=[p for p in folder.glob("*/record.json") if read(p)["request_sha256"]==sha(wire)]
                path,=actual
                assert read(path.with_name("request.json"))==wire
                assert sha(read(path.with_name("response.json"))["answer"])==r["answer_sha256"]
                route_receipts["matched_empty_actor"]+=1
                final_answers[u,j] = read(path.with_name("response.json"))["answer"]
                grades.append(r["Qwen"])
                other.append(r["GPT"])
            flags=[None if v is None else v >= (3 if n else 2) if bu else v<3 for v in grades]
            new="fail" if False in flags else "unknown" if None in flags else "pass"
            changes.append(dict(track=label,old=old,new=new,qwen=grades,gpt=other,earlier_selected=reference[u,"SELECTED",n]))
        final_outcomes[u,label] = new
        summary[label].update({"old_"+old:1,"new_"+new:1})
print(json.dumps(dict(reach=reach,root_results=summary,changed=changes,wire_verification=route_receipts),indent=2))
