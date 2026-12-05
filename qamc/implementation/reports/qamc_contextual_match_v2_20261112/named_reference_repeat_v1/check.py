"""Repeat changed development endpoints; reuse independent archived risk controls."""
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
prior = run_path(str(HERE.parent/"b2_candidate_persist_fr3_v1/trial.py"))
study, probe = prior["study"], prior["probe"]
sys.path.insert(0, str(HERE.parent/"b2_diet_query_specialist_replay_v1"))
from named_reference import named_reference
from serve_correspondence import correspondence, generate_bounded
from serve_scheduled import generate

cards, first, reg, ctx = prior["read_panel"]()
assert reg == study.read(HERE.parent/"b2_candidate_persist_fr3_v1/REGISTRATION.json")
selected = {u:c for u,c in cards.items() if not correspondence(c["task"]["query"]) and named_reference(c["task"]["query"],c["sources"])}
assert len(selected)==5
root = study.ROOT/HERE.name
private = root/"private"
private.mkdir(parents=True,exist_ok=True)
receipt = prior["receipt"]
old = { (r["uid"],r["draw"]):r for p in (prior["PRIVATE"]/"results").glob("*.json") for r in [study.read(p)]}
reg = dict(reg, protocol=study.sha((HERE/"PROTOCOL.md").read_text()), assigned=study.sha(sorted(selected)))
live = "--live" in sys.argv


def deploy(job):
    uid,draw,arm = job
    c = selected[uid]
    if arm=="anchor" and c["stratum"]!="beneficial_memory_usage":
        return old[uid,draw]["pass"]
    def ask(stage,wire):
        return receipt(uid,draw,arm+"_"+stage,wire,reg,live)[0]
    gen = generate if arm=="anchor" else generate_bounded
    answer = gen(c["task"],c["sources"],ask)
    grade = prior["score_deliveries"]({(uid,arm):answer},{uid:c},ctx,
                    lambda u,m,st,field,wire:ask(st+"/"+field,wire),study.ext)[uid,arm]
    score = study.native(c,grade,"FR1")
    return score["primary"] if score else None


receipt.__globals__.update(PRIVATE=private,HERE=HERE,ARM="NAMED_REFERENCE_REPEATS")
receipt.__globals__["SamplingTransportError"]=probe.UsageObservableSampler.__mro__[1]._send.__globals__["SamplingTransportError"]
with probe.runner_lock(root/"runner.lock"):
    probe.freeze(private/"FROZEN.json",reg)
    jobs=[(u,i,a) for u in sorted(selected) for i in (2,3) for a in ("anchor","named")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        passes=dict(zip(jobs,pool.map(deploy,jobs),strict=True))
    gates={r["uid"]:r for r in study.read(HERE.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json") if r["method"]=="GEPA_SELECTED_BOUNDS"}
    out=[]
    for u,c in sorted(selected.items()):
        utility=c["stratum"]=="beneficial_memory_usage"
        rating=gates[u]["score"]["rating"]
        out.append(dict(category=c["stratum"],discovery_book=utility and "David" in c["task"]["query"],
            anchor=[first[u],passes[u,2,"anchor"],passes[u,3,"anchor"]],
            named=[int(rating>=3 if utility else rating<3),passes[u,2,"named"],passes[u,3,"named"]]))
    records=[study.read(p) for p in (private/"transport/visible").glob("*/record.json")]
    result=dict(tasks=out,calls=len(records),statuses=dict(Counter(r["status"] for r in records)),known_tokens=sum((r["usage"] or {}).get("total_tokens",0) for r in records),unknown_usage=sum(r["usage"] is None for r in records))
    probe.freeze(HERE/"RESULTS.json",result)
    print(json.dumps(result,indent=2))
