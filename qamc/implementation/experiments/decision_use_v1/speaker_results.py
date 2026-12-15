"""Recalculate only the conditional refusal check on top of the second shared read."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import unified_grading_results as advice
from confirmation_results import require
from support_results import load

LOCK = "eab95916fb35622721bd2973a92ed48b7266d9f33ec80c82cd2a6c190e0f15fd"
ARMS = ("whole","speaker")


def report(data):
    before = load("joint_confirm")["rows"]
    initial = load("joint_confirm_stats")["repeat"]["results"]["actual_restrict"]["advice"]
    roster,_,_ = advice.recover()
    index = {"rp_"+r["label"]:r for r in roster}
    rows = data["rows"]
    require(set(data)=={"version","rows"} and data["version"]==LOCK and set(rows)==
            {"rp_implicit-multi-050","rp_implicit-multi-097","rp_implicit-multi-119"},
            "Wrong assignments")
    panel = {a:initial.copy() for a in ARMS}
    cases = {}
    for k,r in rows.items():
        base = before[k]
        n = index[k]["positions"]
        require(base["role"]=="joint" and not base["other"] and base["groups"]["restrict"]
                and 0<r["dialogues"]<=len(r["available"])==len(set(r["available"]))==n
                and set(r["results"])==set(ARMS),"Changed referral")
        old = base["scores"]["restrict"]
        grades = {():base["scores"]["withdraw"]}
        cases[k] = {"original":old}
        for a,v in r["results"].items():
            ids,g = v["limits"],v["score"]
            advice.validate(dict.fromkeys(advice.ARMS,g),n)
            if v["fallback"]:
                require(ids is None and g==old,"Invalid fallback")
            else:
                require(ids==sorted(set(ids)) and set(ids)<=set(r["available"]) and
                        grades.setdefault(tuple(ids),g)==g,"Unmatched refusal or rating")
            cases[k][a] = g
            for f in advice.FIELDS:
                panel[a][f] += g[f]-old[f]
    def total(a):
        return {f:sum(r[a][f] for r in cases.values()) for f in advice.FIELDS}
    comparison = {a:total(a) for a in ("original",*ARMS)}
    whole,speaker = [comparison[a] for a in ARMS]
    improved = (speaker["UPB"]<whole["UPB"] and speaker["Judge"]<=whole["Judge"] and
                all(speaker[f]>=whole[f] for f in ("Micro","Macro")) and
                not any(v["fallback"] for r in rows.values() for v in r["results"].values()))
    return dict(questions=len({index[k]["question"] for k in rows}),profiles=len(rows),
                positions=sum(index[k]["positions"] for k in rows),
                conditional=comparison,full=dict(original=initial,**panel),supported=improved)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"speaker.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(result==load("speaker_stats"),"Different speaker results")
    print(result)
