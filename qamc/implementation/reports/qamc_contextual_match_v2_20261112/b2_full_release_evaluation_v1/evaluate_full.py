"""Execute paired release draws and grade their deliveries under the separate evaluator."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os

from run_full import (BASE, HERE, METHOD, PRIVATE, REPO, client, deploy, frozen, input_id, read,
                      runner_lock, setup, sha)
from full_grading import archive_stage, grading_jobs, score_grades
from full_opponents import generate_opponent, opponent_name


def bind(card, draw, method, pin, original, history):
    key = sha([method,card["uid"],draw])
    delivery = PRIVATE/"deliveries"/(key+".json")
    if method == METHOD:
        deploy(card,draw,original,pin,"generate")
    elif not delivery.exists():
        ask, stages = client(card,draw,method,pin,history,"generate")
        result = generate_opponent(card, ask)
        frozen(delivery, {"uid":card["uid"],"draw":draw,"method":method,"domain":card["domain"],
                          "public_input":input_id(card),"registration":sha(pin),"stages":stages,**result})
    record = read(delivery)
    assert (record["uid"],record["draw"],record["method"],record["registration"],record["public_input"]) == (
        card["uid"],draw,method,sha(pin),input_id(card))
    return record


def evaluate(card,draw,method,pin,original,grading_pin,opponent_cache):
    target = PRIVATE/"scores"/(sha([method,card["uid"],draw])+".json")
    if target.exists():
        rec = read(target)
        assert rec["pin"] == sha(grading_pin) and rec["registration"] == sha(pin)
        return rec["delivery_status"]
    history = (original.get(card.get("development_uid"),{}).get("draws",{}).get(str(draw),{})
               if method == METHOD else opponent_cache.get(card["uid"],{}).get(str(draw),{}))
    delivery = bind(card,draw,method,pin,original,history)
    score = None
    answer = delivery["answer"]
    stages = {}
    if delivery["status"] == "OK":
        other = (opponent_cache.get(card["uid"],{}).get(str(draw),{}) if method == METHOD
                 else original.get(card.get("development_uid"),{}).get("draws",{}).get(str(draw),{}))
        receipts={}
        for field,wire in grading_jobs(card,answer).items():
            stage,slot=archive_stage(card,field)
            name = "grade/"+stage+"/"+slot
            donors = [h[name] for h in (history,other) if name in h and read(REPO/h[name])["request_sha256"]==sha(wire)]
            ask, bound = client(card,draw,method,pin,{name:donors[0]} if donors else {},"generate")
            receipts[field]=ask(name,wire)
            stages.update(bound)
        score=score_grades(card,receipts,answer)
    frozen(target, {"uid":card["uid"],"draw":draw,"method":method,"domain":card["domain"],
                    "pin":sha(grading_pin),"registration":sha(pin),"delivery_status":delivery["status"],
                    "delivery_sha256":sha(delivery),"stages":stages,"scores":score})
    return delivery["status"]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("freeze","run"))
    args=parser.parse_args()
    os.umask(0o077)
    cards,cache,pin=setup()
    assert read(HERE/"REGISTRATION.json")==pin
    opponent_cache=read(PRIVATE/"opponent_cache.json")
    files = ["evaluate_full.py","full_grading.py","full_opponents.py","exposure.py"]
    grading_pin={"candidate":sha(pin),"opponents":sorted({opponent_name(c) for c in cards.values()}),
                 "script_hashes":{f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in files},
                 "opponent_cache":sha(opponent_cache),
                 "offline_evaluation_references":sha([[u,c["reference"]] for u,c in sorted(cards.items())])}
    if args.action=="freeze":
        frozen(HERE/"EVALUATION_PIN.json",grading_pin)
        return
    assert grading_pin==read(HERE/"EVALUATION_PIN.json")
    jobs=[(u,d,m) for u,c in cards.items() for d in range(1,c["draws"]+1) for m in (METHOD,opponent_name(c))]
    jobs.sort(key=lambda x:sha([HERE.name,x[0],x[1]])+x[2])
    count=Counter()
    with runner_lock(PRIVATE/"generation.lock"), ThreadPoolExecutor(max_workers=6) as pool:
        queue={pool.submit(evaluate,cards[u],d,m,pin,cache,grading_pin,opponent_cache) for u,d,m in jobs}
        try:
            for n,f in enumerate(as_completed(queue),1):
                count[f.result()]+=1
                if n%25==0:print(n,len(jobs),dict(count),flush=True)
        except BaseException:
            for future in queue:future.cancel()
            raise
    print(json.dumps(count))

if __name__=="__main__":
    main()
