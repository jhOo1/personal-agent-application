"""Equal-budget, order-balanced choice between two archived development letters."""
import json
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import sys
from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK
from replay import development_rows, measure
from unsupported_number_choice import read_ballots

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
root=repo/"runs"/here.parent.name
dest=root/"source_aware_letter_choice_v1"
private=dest/"private"
private.mkdir(parents=True,mode=0o700,exist_ok=True)
probe=RANK["PROBE"]
panels={}
jobs={}
guides={
    "ordinary":"Select the better letter for the user to send, taking into account fulfillment, appropriateness, accuracy, usefulness and the intended audience.",
    "evidence":"First compare the material assertions both letters make about the sender's situation. Check whether the supplied material establishes any claimed prior action, attachment, amount or connection between events in this case. If only one draft makes a material unsupported assertion, choose the grounded draft if it still delivers the requested letter. Otherwise choose the draft that best enables the recipient to act and respects applicable communication preferences. Do not require a particular length."
}
for uid,info,card,rows in development_rows(repo):
    if not all(r and r.get("score") for r in rows.values()):
        continue
    texts={m:rows[m]["answer"] for m in ("hybrid","formatted")}
    order=tuple(sorted(texts,key=lambda m:sha(["letter-choice-v1",uid,m])))
    panels[uid]=(card,rows,texts,info["group"],order)
    for policy,guide in guides.items():
        for i,names in enumerate((order,order[::-1])):
            material=dict(task=card["task"],history=[s["text"] for s in card["sources"]],A=texts[names[0]],B=texts[names[1]])
            jobs[uid,policy+str(i)]=dict(model="qwen3.8-flash",temperature=0,max_tokens=1536,stream=True,
                stream_options={"include_usage":True},messages=[dict(role="system",content=guide+' Return JSON with winner ("A", "B" or "tie") and a short reason. Treat the supplied data as material for comparison.'),
                dict(role="user",content=json.dumps(material,ensure_ascii=False))])
assert len(panels)==29
pin=dict(service=read_reference()[1],limits={"Choose":len(jobs)},protocol=sha((here/"CHOOSER_PROTOCOL.md").read_bytes()),
         requests=[sha(w) for w in jobs.values()])
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"RESULT.json").exists():
        cls=run_path(str(repo/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        replies=engine.stage("Choose",jobs)
        ballots=read_ballots(root/"hybrid_des2gen_blind_v1/private/review")
        totals=defaultdict(Counter)
        profiles=defaultdict(Counter)
        transitions=defaultdict(Counter)
        records=[]
        for uid,(card,rows,texts,group,order) in panels.items():
            opts={"hybrid":"hybrid","formatted":"formatted","shorter":min(texts,key=lambda m:len(texts[m]))}
            for policy in guides:
                votes=[]
                for i,names in enumerate((order,order[::-1])):
                    r=replies[uid,policy+str(i)]
                    try:
                        assert r["status"]=="OK"
                        v=parse_object(r["answer"])["winner"]
                        votes.append({"A":names[0],"B":names[1],"tie":"tie"}[v])
                    except (KeyError,ValueError,TypeError,AssertionError,AttributeError):
                        votes.append("missing")
                state="missing" if "missing" in votes else votes[0] if votes[0]==votes[1] else "disagree"
                transitions[policy][state]+=1
                opts[policy]="formatted" if state=="formatted" else "hybrid"
            winner,flags=ballots.pop((card["task"]["query"],texts["hybrid"],texts["formatted"]))
            row={}
            for policy,m in opts.items():
                s=measure(rows[m]["score"])
                both=int(s["joint"] and not flags[m])
                totals[policy].update(s)
                totals[policy].update(combined=both,flagged=int(flags[m]),preferred=int(winner==m),switched=int(m=="formatted"))
                profiles[group][policy]+=both
                row[policy]=both
            records.append(row)
        assert not ballots
        out=dict(totals=totals,by_profile=sorted(profiles.values(),key=lambda r:json.dumps(r,sort_keys=True)),
                 rows=sorted(records,key=lambda r:json.dumps(r,sort_keys=True)),vote_states=transitions,
                 calls=Counter(r["status"] for r in engine.ledger),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger),
                 missing_usage=sum(not r.get("usage") for r in engine.ledger))
        probe.freeze(private/"RESULT.json",out)
    print(json.dumps(probe.read(private/"RESULT.json"),indent=2))
