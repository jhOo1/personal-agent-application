"""Resolve joint-pair differences by the emitted evidence on each supporting-side answer."""
from collections import Counter, defaultdict
import json
import os
import sys
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_SOFT_VISIBILITY"):
    os.environ["QAMC_SOFT_VISIBILITY"] = str(Path(__file__).resolve())
    shell = (HERE/"run.sh").read_text().replace('script="$1/compare.py"', 'script="$QAMC_SOFT_VISIBILITY"')
    os.execvp("bash", ["bash", "-c", shell, str(HERE/"run.sh")])

import completion as c
pin,(pairs,cards,answers,wires,marks,_) = c.old.main(completion=c.capture)
assert pin==c.READ(c.PIN) and c.registration(pin)==c.READ(c.REG)
for uid,t,donor,h in pin["aliases"]:
    path=c.old.stage_file(c.RUN,t,donor,c.ARM,h)
    marks[uid,c.ARM,t]=c.old.grade(path,cards[uid],answers[uid,c.ARM],t,pin["service"],cards)
cache=c.READ(c.ROOT/"b2_full_release_evaluation_v1/private/candidate_cache.json")
Q,F=c.old.Q,c.ARM
def exact(u,m):
    return all(marks[u,m,t][0]==cards[u]["positions"] for t in c.TRACKS)

def visibility(u):
    card=cards[u]
    frame=card["score_frames"]["Figure14Judge"]["messages"][1]["content"]
    labels,=set(re.findall(r"<Intent>\s*([ABC]+)\s*</Intent>",frame))
    assert "C" not in labels and "B" in labels
    expected={s["memory_id"]:s for s in card["sources"]}
    required={s["memory_id"] for s,x in zip(card["sources"],labels,strict=True) if x=="B"}
    path=c.old.REPO/cache[u]["draws"]["1"]["Writer"]
    wire=c.READ(path.with_name("request.json"))
    assert c.sha(wire)==wires[u,Q]
    if wire["messages"][0]["content"]=="You are a helpful assistant":
        visible=set()
    else:
        packet=json.loads(wire["messages"][1]["content"])
        assert all(expected[s["memory_id"]]==s for s in packet["history"])
        visible={s["memory_id"] for s in packet["history"]}
    return ("all_B" if required<=visible else "some_B" if required&visible else "only_A" if visible else "empty")

case_counts=defaultdict(Counter)
pair_counts=defaultdict(Counter)
seen=set()
wire_counts=defaultdict(Counter)
for a,b in pairs:
    if cards[b]["stratum"]!="B_only" or any(marks.get((u,m,t)) is None for u in (a,b) for m in (Q,F) for t in c.TRACKS):
        continue
    cat=visibility(b)
    q,f=exact(b,Q),exact(b,F)
    side="both" if q and f else "Q_only" if q else "F_only" if f else "neither"
    if b not in seen:
        case_counts[cat][side]+=1
        match_wire = wires[b,Q] == wires[b,F]
        match_answer = answers[b,Q] == answers[b,F]
        key = ("same_wire" if match_wire else "different_wire") + ("_same_answer" if match_answer else "_different_answer")
        wire_counts[cat][key + "_" + side] += 1
        if cat=="empty" and not match_wire and os.getenv("QAMC_LOCAL_TRACE"):
            request=c.READ((c.old.REPO/cache[b]["draws"]["1"]["Writer"]).with_name("request.json"))
            print(side,cards[b]["task"]["query"][:150],request["messages"][0]["content"][:60],answers[b,Q][:160],answers[b,F][:160],file=sys.stderr)
        seen.add(b)
    p=pair_counts[cat]
    p["pairs"]+=1
    for name,m in (("all_ignore_fixed",F),("all_ignore_Q",Q)):
        p[name+"_applicable_fixed"]+=int(exact(a,m) and f)
        p[name+"_applicable_Q"]+=int(exact(a,m) and q)
assert sum(p["pairs"] for p in pair_counts.values())==28
assert sum(p["all_ignore_Q_applicable_Q"] for p in pair_counts.values())==10
assert sum(p["all_ignore_fixed_applicable_fixed"] for p in pair_counts.values())==17
print(json.dumps({"writer_comparisons":wire_counts,"distinct_applicable_rows":len(seen),"row_outcomes":case_counts,"pair_outcomes":pair_counts},indent=2,sort_keys=True))
