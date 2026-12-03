"""Credit exact historical candidate deliveries and grades before sending open release slots."""
from collections import Counter
import json
import os
import sys
from evaluate_full import (HERE, PRIVATE, METHOD, REPO, archive_stage, client, deploy, frozen,
                           grading_jobs, read, runner_lock, score_grades, setup, sha)


def offline(event, args):
    if event.startswith("socket."):
        raise RuntimeError("Offline archive replay")


def main():
    os.umask(0o077)
    sys.addaudithook(offline)
    cards,cache,pin=setup()
    assert pin==read(HERE/"REGISTRATION.json")
    gpin=read(HERE/"EVALUATION_PIN.json")
    assert gpin["candidate"]==sha(pin)
    count=Counter()
    with runner_lock(PRIVATE/"generation.lock"):
        for c in cards.values():
            history=cache.get(c.get("development_uid"),{})
            if c["domain"]=="BenchPreS" or not history:
                continue
            for dk,h in history["draws"].items():
                draw=int(dk)
                key=sha([METHOD,c["uid"],draw])+".json"
                deploy(c,draw,cache,pin,"read")
                delivery=read(PRIVATE/"deliveries"/key)
                count["verified_deliveries_or_retained_failures"]+=1
                grades=None
                ask,stages=client(c,draw,METHOD,pin,h,"read")
                if delivery["status"]=="OK":
                    jobs=grading_jobs(c,delivery["answer"])
                    receipts={}
                    for field,wire in jobs.items():
                        name="grade/"+"/".join(archive_stage(c,field))
                        if name not in h or read(REPO/h[name])["request_sha256"]!=sha(wire):
                            break
                        receipts[field]=ask(name,wire)
                    if len(receipts)!=len(jobs):
                        count["needs_grading"]+=1
                        continue
                    grades=score_grades(c,receipts,delivery["answer"])
                frozen(PRIVATE/"scores"/key,{"uid":c["uid"],"draw":draw,"method":METHOD,
                       "domain":c["domain"],"pin":sha(gpin),"registration":sha(pin),
                       "delivery_status":delivery["status"],"delivery_sha256":sha(delivery),
                       "stages":stages,"scores":grades})
                count["bound_scoring_slots"]+=1
    assert count["verified_deliveries_or_retained_failures"]==233
    print(json.dumps(count,sort_keys=True))

if __name__=="__main__":
    main()
