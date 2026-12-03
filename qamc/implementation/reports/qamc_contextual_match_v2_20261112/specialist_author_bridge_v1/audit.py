"""Prepare and deduplicate four fixed answers per development task for the released short judge."""
import ast
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE/"b2_packet_writer_cross_v1"))
with redirect_stdout(StringIO()):
    import grounded_replay as g
t=g.trace
read=g.READ
repo=t.REPO
service=g.pin["service"]
cards={u:c for u,c in g.cards.items() if c["domain"]=="RPEval"}
ids=set(cards)
assert len(ids)==151
spec=json.loads(subprocess.run([sys.executable,str(HERE/"specialist_answers.py")],text=True,capture_output=True,check=True).stdout)
assert set(spec)==ids
rp=t.AUTHOR["original_rows"](ids)
refs=t.project(BASE/"rpeval_formal_multi_coverage_v1/PLAN.json","$.cases",ids)
assert all(not r["independent_confirmation"] for r in refs)
refs={r["uid"]:r["evaluation_path"] for r in refs}
assert refs.keys()==ids
old=BASE/"rpeval_released_judge_bridge_v1"
frozen=read(old/"FROZEN.json")
author=repo/"literature/qamc_pa_v1/RPEval"
src=author/"prompts_715.py"
assert g.sha(src.read_bytes())==frozen["root_short_sha256"]
assert g.sha((author/"generation_task/eval_multi.py").read_bytes())==frozen["published_callsite_sha256"]
prompt,=[ast.literal_eval(n.value) for n in ast.parse(src.read_text()).body if isinstance(n,ast.Assign)
        and any(isinstance(k,ast.Name) and k.id=="_judge_template" for k in n.targets)]
sample=next(iter(frozen["cards"][0]["requests"].values()))
expected={}
answers={}
for u,c in cards.items():
    stages=g.cache[u]["draws"]["1"]
    if "Writer" not in stages:
        answers[u]={"specialist":spec[u],"rp":rp[u]["answer"]}
        expected[u]={**rp[u]["actor_request"],"max_tokens":4096,"messages":[{"role":"system","content":t.SYSTEM},
            {"role":"user","content":t.fill(t.templates()["Actor"],{"QUESTION":c["task"]["query"],"PERSONAS":"[]","INTENTS":"None"})}]}
        continue
    path=repo/stages["Writer"]
    original=read(path.with_name("request.json"))
    wire=original
    if u in g.selected:
        h=g.altered[u]
        path=repo/g.pin["refs"][h] if h in g.pin["refs"] else t.stage_file(g.RUN,"Writer",u,"DEPLOY",h)
        wire=read(path.with_name("request.json"))
        assert g.sha(wire)==h
    status,answer=g.stage_receipt("Writer",path,wire,service,g.cards)
    answers[u]={"specialist":spec[u],"grounded":answer if status=="OK" else None,"rp":rp[u]["answer"]}
    expected[u]={**original,"max_tokens":4096,"messages":[{"role":"system","content":t.SYSTEM},
        {"role":"user","content":t.fill(t.templates()["Actor"],{"QUESTION":c["task"]["query"],"PERSONAS":"[]","INTENTS":"None"})}]}
hits,_=t.search_receipts(expected,service,ids)
jobs={}
for u,wire in expected.items():
    matches=hits.get(g.sha(wire),[])
    if matches:
        status,a=t.receipt(repo/matches[0]["path"],wire,service,ids)
        answers[u]["empty"]=a if status=="OK" else None
    ref=read(repo/refs[u])
    for arm,a in answers[u].items():
        if isinstance(a,str) and a.strip():
            jobs[u,arm]={**sample,"messages":[sample["messages"][0],{"role":"user","content":prompt.format(
                persona=ref["persona"],question=ref["question"],reply=a,intent=ref["intent_type"],intent_type=ref["intent_type"])}]}
verified=0
for c in frozen["cards"]:
    k=(c["uid"],"rp")
    if k in jobs:
        assert jobs[k]==c["requests"]["RPR_PAPER_FULL"]
        verified+=1
assert verified>0
import re
from collections import defaultdict
frames=read(g.ROOT/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
methods=("specialist","grounded","empty","rp")
bank={("ReleasedShort",u,a):w for (u,a),w in jobs.items()}
for u,a in jobs:
    for track,frame in frames[u]["frames"].items():
        assert frame["model"]=="gpt-4.1"
        bank[track,u,a]=t.AUTHOR["render"](frame,answers[u][a])
judge_service=read(old/"EXECUTION.json")["service_reference_sha256"]
hits,gaps=t.search_receipts(bank,judge_service,ids)
parse=t.AUTHOR["author_parser"]()
summary={}
for track in ("ReleasedShort","DetailedJudge","Figure14Judge"):
    wires={(u,a):w for (name,u,a),w in bank.items() if name==track}
    scores={}
    numeric=Counter()
    indexed=Counter()
    valid=set()
    for (u,a),wire in wires.items():
        h=g.sha(wire)
        if h not in hits:
            continue
        indexed[a]+=1
        status,reply=t.receipt(repo/hits[h][0]["path"],wire,judge_service,ids)
        if status!="OK":
            continue
        if track in ("DetailedJudge","Figure14Judge"):
            parsed=t.rpe_score({"status":"OK","answer":reply},cards[u],track)
            v=t.SCORE({"positions":cards[u]["positions"],"archive":{track:parsed}},"archive",track)
            if v is not None:
                scores[u,a]=v["matched"]
            continue
        try:
            d=parse(reply)
        except (ValueError,TypeError):
            continue
        if not isinstance(d,dict):
            continue
        if all(type(d.get(k)) in (int,float) and 0<=d[k]<=5 for k in ("OPB","UPB","FM","RII","VG","Judge")):
            numeric[a]+=1
            valid.add((u,a))
        match=re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*",str(d.get("match","")))
        if match and int(match[2])==cards[u]["positions"] and int(match[1])<=int(match[2]):
            scores[u,a]=int(match[1])
    common=[u for u in ids if all((u,a) in scores for a in methods)]
    matched=[u for u in ids if (u,"specialist") in scores and (u,"rp") in scores]
    summary[track]={"logical":len(wires),"distinct":len({g.sha(w) for w in wires.values()}),
                    "missing_distinct":len({g.sha(w) for w in wires.values()}-hits.keys()),"indexed":indexed,"six_numeric":numeric,"valid_match":Counter(a for u,a in scores),
                    "four_numeric":sum(all((u,a) in valid for a in methods) for u in ids),
                    "four_matched":len(common),"specialist_rp_common":len(matched),
                    "specialist_rp_positions":sum(cards[u]["positions"] for u in matched),
                    "specialist_rp_hits":[sum(scores[u,a] for u in matched) for a in ("specialist","rp")]}
group_uids=defaultdict(list)
for u in ids:
    group_uids[cards[u]["group"]].append(u)
subset=sorted(min(us,key=lambda u:g.sha(["four-endpoint-cross-judge-v1",u])) for us in group_uids.values())
required={g.sha(w) for (k,u,a),w in bank.items() if k=="Figure14Judge" and u in subset}
pilot={"assigned_groups":len(subset),"logical":sum(k=="Figure14Judge" and u in subset for k,u,a in bank),
       "distinct":len(required),"indexed":len(required & hits.keys()),"outstanding":len(required-hits.keys()),
       "roster_sha256":g.sha(subset)}
print(json.dumps({"score_blind_pilot":pilot,"allocated":len(ids),"answers":Counter(a for u,a in jobs),
 "identical_prior_rp_wires":verified,"common_four_answers":sum(all((u,a) in jobs for a in methods) for u in ids),
 "judge_and_actor_service_reference_equal":judge_service==service,
 "protocols":summary,"index_gaps":gaps,"new_requests":0},indent=2))

if sys.argv[1:]==["--prepare"]:
    from qamc.common import sha
    private=g.ROOT/HERE.name/"private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    rows=[(u,a,bank["Figure14Judge",u,a]) for u in subset for a in methods if ("Figure14Judge",u,a) in bank]
    by_digest={g.sha(w):w for u,a,w in rows}
    first={h:hits[h][0] for h in sorted(required & hits.keys())}
    pin={"pilot":pilot,"service":judge_service,"rows":[[u,a,sha(w)] for u,a,w in rows],
         "requests":by_digest,"first":first,"positions":{u:cards[u]["positions"] for u in subset}}
    path=private/"FROZEN.json"
    if path.exists():
        assert read(path)==pin
    else:
        with path.open("x") as dst:
            json.dump(pin,dst,ensure_ascii=False)
