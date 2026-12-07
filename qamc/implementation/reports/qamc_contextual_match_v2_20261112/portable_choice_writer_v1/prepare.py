from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json

here=Path(__file__).resolve().parent
policy=run_path(str(here/"policy.py"))["adapt"]
with redirect_stdout(StringIO()):
    ctx=run_path(str(here.parent/"integrated_preference_gaps_v1/exposure.py"))
root=ctx["p"]["ROOT"]
read,sha=ctx["p"]["read"],ctx["p"]["sha"]
old=root/"qamc_agreed_one_support_v1/private"
enrolled=set(read(old/"SETTLED.json")["writers"])
assert len(enrolled)==47 and enrolled<=ctx["empty_ids"].keys()
discovery=read(root/"optional_source_exchange_v1/private/FROZEN.json")["digests"]["DetailedJudge"]
cards=ctx["schedule"]
groups={cards[u]["group"] for u,_,_ in discovery}
ordered=iter(cards)
jobs,links,rows={},{},{}
def capture(task,sources,request):
    uid=next(ordered)
    assert task==cards[uid]["task"] and sources==cards[uid]["sources"]
    def observe(stage,wire):
        if uid in enrolled and stage in ("Actor","Writer"):
            base=ctx["adapt"](task["query"],wire)
            assert sha(base)==ctx["practice"].get(uid,ctx["setup"]["terminal"][uid][1])
            n=ctx["narrow"]
            card=cards[uid]
            family=n["families"][json.dumps(task,sort_keys=True)]
            history=n["histories"][json.dumps([task,sources],sort_keys=True)]
            score=ctx["practice_scores"].get(uid,n["indexed"][family,history]["scores"]["old"])
            rows[uid]=dict(positions=card["positions"],stratum=card["stratum"],group=card["group"],
                           discovery=card["group"] in groups,archive=score)
            for arm,w in (("CURRENT",base),("CHOICE",policy(base))):
                h=sha(w)
                jobs[h,arm]=w
                links[uid,arm]=h
        return request(stage,wire)
    return ctx["policy"](task,sources,observe)
with redirect_stdout(StringIO()):
    ctx["p"]["measure"](capture)
assert set(rows)==enrolled

print(json.dumps(dict(jobs=[[h,a,w] for (h,a),w in jobs.items()], links=[[u,a,h] for (u,a),h in links.items()],rows=rows),ensure_ascii=False))
