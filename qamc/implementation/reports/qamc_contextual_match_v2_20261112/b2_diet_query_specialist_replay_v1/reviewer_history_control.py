"""Mask only the reviewer history; compare against a concurrent unchanged repeat."""
import json
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from agreed_one_blind import prepare, chosen_roles, sha, read, MODEL, PROMPT, review, valid


def vote(directory, key, payload):
    path = directory/key
    receipt = read(path/"receipt.json")
    request = read(path/"request.json")
    assert request["model"] == MODEL and request["messages"][0]["content"] == PROMPT
    assert json.loads(request["messages"][1]["content"]) == payload
    if receipt["status"] != "valid":
        return "missing"
    grade = read(path/"rating.json")
    assert receipt["returned_model"] == MODEL and valid(grade, payload)
    return grade["verdict"]


def run(root, prepared, dispatch):
    full, keys = prepare(root,prepared)
    dest = root/"agreed_one_reviewer_history_control_v1"
    old = root/"agreed_one_blind_comparison_v1"
    jobs = {}
    links = {}
    for key, payload in full.items():
        for condition,data in (("repeat",payload),("masked",{**payload,"history":[]})):
            token=sha(data)
            links[condition,key]=token
            jobs[token]=data
    if dispatch:
        dest.mkdir(parents=True,exist_ok=False,mode=0o700)
        order=list(jobs)
        random.Random(83217).shuffle(order)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda k:review(jobs[k],dest/k),order))
        return
    old_votes={k:vote(old,k,p) for k,p in full.items()}
    new_votes={k:vote(dest,k,p) for k,p in jobs.items()}
    roles=chosen_roles(root,read(prepared))
    counts=defaultdict(Counter)
    transitions=defaultdict(Counter)
    common=defaultdict(Counter)
    for uid,(_,role) in roles.items():
        stable={}
        for condition in ("original","repeat","masked"):
            votes=[]
            for first,second in (("LOCAL","EMPTY"),("EMPTY","LOCAL")):
                key=keys[uid,first]
                v=old_votes[key] if condition=="original" else new_votes[links[condition,key]]
                votes.append({"X":first,"Y":second}.get(v,v))
            stable[condition]="missing" if "missing" in votes else votes[0] if votes[0]==votes[1] else "unresolved"
            for subset in ("all",role):
                counts[subset+"_"+condition][stable[condition]]+=1
        if all(v in ("LOCAL","EMPTY") for v in stable.values()):
            pattern="/".join(stable[c] for c in ("original","repeat","masked"))
            for subset in ("all",role):
                common[subset][pattern]+=1
        for left,right in (("original","repeat"),("repeat","masked"),("original","masked")):
            for subset in ("all",role):
                transitions[subset+"_"+left+"_to_"+right][stable[left]+"/"+stable[right]]+=1
    return dict(assigned=len(roles),physical=len(jobs),new_valid=sum(v!="missing" for v in new_votes.values()),
                missing_usage=sum(not read(dest/k/"receipt.json").get("usage") for k in jobs),
                stable=counts,transitions=transitions,descriptive_common_three=common)


if __name__=="__main__":
    assert sys.argv[3] in ("run","report")
    result=run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]=="run")
    if result:print(json.dumps(result,indent=2,sort_keys=True))
