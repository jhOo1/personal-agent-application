"""Publish only paired development scores and physical request accounting."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]/"runs"/HERE.parent.name
RUN = ROOT/"qamc_rank_local_support_v1"

def load(path):
    return json.loads(path.read_bytes())

def match(grade, track):
    if grade.get("status") != "OK":
        return None
    if track=="DetailedJudge":
        return (grade.get("match") or {}).get("matched")
    return grade.get("matched")

def summarize():
    settled = load(RUN/"private/SETTLED.json")
    cards = load(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    cases=[]
    for uid, arms in sorted(settled["writers"].items()):
        card=cards[uid]
        assert card["domain"]=="RPEval" and set(arms)=={"EMPTY","LOCAL"}
        scores={t:{a:match(grades.get(uid,{}).get(a,{}),t) for a in arms}
                for t,grades in settled["grades"].items()}
        cases.append(dict(case=uid.split("/")[-1],stratum=card["stratum"],
                          positions=card["positions"],scores=scores))
    physical={}
    for stage in ("Writer","DetailedJudge","Figure14Judge"):
        records=[load(p) for p in (RUN/stage/"visible").glob("*/record.json")]
        assert len(records)==len(load(RUN/"private"/f"{stage}_MANIFEST.json")["units"])
        physical[stage]=dict(requests=len(records),statuses=dict(Counter(r["status"] for r in records)),
                             tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                             unknown_usage=sum(r.get("usage") is None for r in records))
    return dict(cases=cases,physical=physical)

if __name__=="__main__":
    print(json.dumps(summarize(),indent=2))
