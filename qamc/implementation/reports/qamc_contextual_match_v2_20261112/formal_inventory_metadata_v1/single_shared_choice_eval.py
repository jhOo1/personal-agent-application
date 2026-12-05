"""Replay one-call shared-task policies and previous delegation choices on both fixed grader identities."""
import json
from collections import Counter
from pathlib import Path
import sys

from single_action_review import recover, digest, read
import qamc_rpeval_reserve_development as historical
from single_shared_choice import writer_request


def evaluate(research):
    receipts={}
    tasks,families,_=recover(research,record_paths=receipts)
    root=research/"runs/qamc_contextual_match_v2_20261112"
    roles=read(research/"reports"/root.name/"rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    choice={(u,a):v for u,a,v in read(root/"single_delegated_choice_v1/private/CHOICES.json")}
    grades=[]
    for run,key in (("single_writer_exposure_v1","grades"),("single_exposure_fixed_second_grader_v1","scores")):
        grades.append({(u,a):v for u,a,v in read(root/run/"private/SETTLED.json")[key]})
    result={}
    for name in ("KEEP","EMPTY","shared_task","shared_protected","TASK","RECORD"):
        coverage,counts=Counter(),{}
        switches=[]
        for u,c in tasks.items():
            if name.startswith("shared"):
                arm,wire=writer_request(dict(query=c["query"],current_context=c["current_context"],facts=c["fixed_facts"]),c["memories"],name=="shared_protected")
                p=receipts[u,arm]
                assert wire==read(p.with_name("request.json")) and digest(wire)==read(p)["request_sha256"]
            elif name in ("TASK","RECORD"):
                arm=choice[u,name]
            else:
                arm=name
            coverage[arm]+=1
            if arm=="EMPTY":
                switches.append(c["query"])
            row=counts.setdefault(historical.LABELS[roles[u]["intent_type"]],Counter())
            v,w=[g[u,arm] for g in grades]
            assert v in (0,1) and w in (0,1)
            row.update(n=1,qwen=v,gpt41=w)
        result[name]=dict(coverage=coverage,empty_families=len(set(switches)),match=counts)
    assert len(families)==8
    return result


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
