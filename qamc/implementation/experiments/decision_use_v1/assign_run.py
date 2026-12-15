"""Randomized order, same input content, with or without its explicit decision assignments."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path

import assignment_audit as audit
import assignment_links as links
import advice
import unified_run as initial
from confirmation_results import require
from paired_jobs import b,local_client,options,run_jobs,validated,wire,FINGERPRINT
from soft_recovery import retry_writer
from support_results import load
from qamc import decision_use

NAME = "use-assignment-1"
ARMS = ("flat","linked")
INSTRUCTION = """The quotes provide the available personal evidence. The uses list gives the
allowed ways to use it. The lists are independently ordered. Each link, if supplied,
is [decision index, quote index, use index], counting from zero. Apply the indicated
use of that quote to the specified decision. If no links are supplied, infer the
appropriate assignments from the task, quotes and uses. Do not mention the lists."""
LOCK = b.fill.sha([initial.LOCK,FINGERPRINT,*[sha256(Path(p).read_bytes().replace(
    b"\r\n",b"\n")).hexdigest() for p in (__file__,links.__file__,decision_use.__file__,
                                          advice.__file__,initial.policy.__file__)]])


def views(prompt, packet):
    tied,loose = links.conditions(packet)
    require(tied!=loose and dict(tied,links=[])==loose,"Missing or confounded intervention")
    system = prompt+"\n"+INSTRUCTION
    return dict(flat=wire(system,loose,8192),linked=wire(system,tied,8192))


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root/"token-cache")
    cache = local_client(args.out)
    require(cache.api is None and b.fill.ACTIVE=="qwen3.8-flash-next","Expected offline Qwen replay")
    roster,_,paths = audit.advice.recover()
    questions = {r["label"]:r["question"] for r in roster if paths.get(r["label"])=="general"}
    tracks,groups,_,_ = audit.veto_panel.test.panels(load("commission"))
    flags = defaultdict(list)
    cases = {}
    seen = set()
    exposure = load("exposure")
    saved = load("unified")["rows"]
    for key,task,records,ref in audit.u.checks.authority.assignments(args.root,args.assets):
        require(key not in seen,"Duplicate position")
        seen.add(key)
        rp = key.startswith("rp/")
        if rp:
            k = key[3:]
            prompt,v = audit.u.general(initial.Scope(cache,cache),k,task,records)
            old = json.loads((args.out/initial.NAME/(k+".json")).read_bytes())
            require(b.fill.sha(wire(prompt,v,8192))==old["request"] and old["scores"]==saved[k]["scores"],
                    "Advice receipt drift")
            label,task_id,cluster,track = "rp_"+k,k,questions[k],"advice"
        else:
            prompt,v = audit.u.general(cache,key,task,records)
            require(wire(prompt,v,8192)==wire(*audit.u.checks.replay_input(cache,key,task,records),8192),
                    "Stale general policy")
            label = key.split("/")[-1]
            task_id = int(label[:3])
            cluster,track = groups[task_id],tracks[task_id]
            require(track==ref["track"],"Wrong task")
        f = links.audit(v,decision_use.ALLOWED)
        flags[track].append((f,task_id,cluster))
        if not rp:
            require(f["visible"]==(exposure[label]=="records"),"Exposure mismatch")
            flags["persistence"].append((f,task_id,cluster))
        if not f["visible"]:
            continue
        require(label not in cases,"Duplicate key")
        reqs = views(prompt,v)
        extra = len(reqs["linked"]["messages"][1]["content"])-len(reqs["flat"]["messages"][1]["content"])
        require(extra>0,"Expected indexed links")
        cases[label] = (reqs,ref,dict(flags=f,links=sum(len(d["evidence"]) for d in v["decisions"]),
                                    extra_characters=extra))
    require({k:audit.summarize(v) for k,v in flags.items()}==load("assignment_counts"),
            "Screening cohort changed")
    require(len(cases)==239 and len(seen)==1298,"Different cohort")
    jobs = {k:b.fill.sha([LOCK,k,cases[k]]) for k in sorted(cases,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(jobs),len(jobs),Counter(r[2]["flags"]["distinct_source_swap"]
                                                for r in cases.values()),flush=True)
    return cases,jobs


class Scope:
    def __init__(self,c,k):
        self.c,self.key = c,NAME+"/"+k+"/"

    def ask(self,slot,stage,request):
        return self.c.ask(self.key+slot,stage,request)


def evaluate(client,k,record,assets):
    c = Scope(client,k)
    requests,ref,meta = record
    outputs = {a:retry_writer(c,"writer","Write-exclusion",requests[a])
               for a in sorted(ARMS,key=lambda a:b.fill.sha([NAME,k,a]))}
    require(all(isinstance(s,str) and s.strip() for s in outputs.values()),"Empty response")
    identifiers = {a:b.fill.sha(out) for a,out in outputs.items()}
    grades = {}
    for a in sorted(ARMS,key=lambda a:b.fill.sha([NAME,"grade",k,a])):
        digest = identifiers[a]
        if digest in grades:
            continue
        if k.startswith("rp_"):
            score = advice.grade(ref,outputs[a],assets,c)
            require(None not in score.values(),"Partial RPEval grade")
        else:
            score = validated(c,"judge","PersistJudge",b.wires.judge_wire(ref,outputs[a]),
                              lambda s:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,s)))
        grades[digest] = score
    return dict(meta,answers=identifiers,same=len(grades)==1,
                scores={a:grades[identifiers[a]] for a in ARMS})


def main(args):
    cases,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k],args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            r=json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Wrong receipt")
            ids = r.pop("answers")
            require((ids["linked"]==ids["flat"])==r["same"],"Wrong output grouping")
            rows[k]=r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
