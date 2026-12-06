"""Check existing same-evidence fresh writer draws on uncovered applicable inputs."""
from collections import Counter
import json
from pathlib import Path
import sys
from current_anchor import analyze, read


def evaluate(root):
    folder=root/"feasible_fallback_writer_v1/private"
    settled=read(folder/"SETTLED.json")
    assert read(folder/"FROZEN.json")["service"]==read(root/"b2_direct_packet_v1/private/FROZEN.json")["service"]
    def project(targets,result,cards,refs,by_input):
        out=Counter()
        winners=set()
        for uid in targets:
            if any(result[uid][m] is not False for m in ("anchor","rp","adapter")):
                continue
            out["assigned"]+=1
            if uid not in settled["writers"]:
                continue
            out["enrolled"]+=1
            perfect={}
            for arm in ("GENERAL","FEASIBLE"):
                valid=True
                hits=[]
                for t in ("DetailedJudge","Figure14Judge"):
                    grade=settled["grades"][t].get(uid,{}).get(arm,{})
                    field=grade.get("match") if t=="DetailedJudge" else grade
                    if grade.get("status")!="OK" or not field or field.get("positions")!=cards[uid]["positions"]:
                        valid=False
                    else:
                        hits.append(field["matched"]==field["positions"])
                perfect[arm]=all(hits) if valid else None
                out[arm+"/"+str(perfect[arm])]+=1
            if any(v is True for v in perfect.values()):
                winners.add(cards[uid]["group"])
                out["any_success"]+=1
            out["pair/"+str(perfect["GENERAL"])+"/"+str(perfect["FEASIBLE"])]+=1
        out["success_groups"]=len(winners)
        return out
    return analyze(root,project)


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
