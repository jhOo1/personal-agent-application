"""Recover all four fixed answers on each residual reread. Share identical ratings per case."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import advice_review_run as run
from confirmation_results import require
from paired_jobs import b, local_client, options, run_jobs, FINGERPRINT

MODELS = ("glm-5.3-flash","deepseek-flash")
ARMS = ("deployed","optional","decisive","review")
LOCK = b.fill.sha([run.LOCK,sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])


def prepare(args):
    cases,ids = run.prepare(args)
    others,_ = run.direct.prepare(args)
    cache = local_client(args.out)
    inputs = {}
    groups = {}
    for k, (body,ref,_,controls) in cases.items():
        file = json.loads((args.out/run.NAME/(k+".json")).read_bytes())
        require(file["input"]==ids[k] and file["policy"]==FINGERPRINT,"Input mismatch")
        texts = dict.fromkeys(ARMS,body["draft"])
        slot = run.NAME+"/"+k
        raw = run.ask(cache,slot+"/inspect","Review",run.wire(run.link.REVIEW+run.participant.SCOPE,body,4096))
        choice,edit = run.select(body,raw)
        require(choice==file["decision"],"Changed decision")
        if edit:
            texts["review"] = run.trial.retry_writer(cache,slot+"/review","Write-exclusion",edit)
        require(b.fill.sha(texts["review"])==file["answers"]["review"],"Changed revision")
        if not controls:
            controls,parent_ref,_ = others[k]
            require(ref==parent_ref,"Different auxiliary case")
            file = json.loads((args.out/run.direct.NAME/(k+".json")).read_bytes())
            slot = run.direct.NAME+"/"+k+"/write"
        for a in run.direct.ACTIONS:
            texts[a] = run.trial.retry_writer(cache,slot+"/"+a,"Write-exclusion",controls[a])
            require(b.fill.sha(texts[a])==file["answers"][a],"Changed role control")
        tags = {a:b.fill.sha(t) for a,t in texts.items()}
        order = list(dict.fromkeys(tags.values()))
        groups[k] = {a:order.index(tags[a]) for a in ARMS}
        for a in ARMS:
            key = k+"_"+str(groups[k][a])
            require(inputs.setdefault(key,(ref,texts[a]))==(ref,texts[a]),"Text mismatch")
    return inputs,groups


def grade(args,model,data,groups):
    name = "advice-review-grading-1-"+model
    jobs = {k:b.fill.sha([LOCK,model,k,data[k]]) for k in sorted(data,key=lambda k:b.fill.sha([name,k]))}

    class Scorer:
        def __init__(self,client,k):
            self.client = client
            self.prefix = name+"/"+k+"/"

        def ask(self,slot,stage,request):
            require(stage in ("DetailedJudge","JudgeField") and request["model"]==b.fill.SOURCE,
                    "Unexpected generation")
            return self.client.ask(self.prefix+slot,stage,request)

    def evaluate(c,k):
        ref,text = data[k]
        values = run.trial.previous.prior.advice.grade(ref,text,args.assets,Scorer(c,k))
        require(None not in values.values(),"Missing rating")
        return dict(model=model,scores=values,answer=b.fill.sha(text))

    print(LOCK, model, b.fill.sha(jobs), len(data),flush=True)
    with patch.object(b.fill,"ACTIVE",model):
        run_jobs(args,name,jobs,evaluate)
    if args.live or args.replay:
        scores = {}
        for k,v in jobs.items():
            obs = json.loads((args.out/name/(k+".json")).read_bytes())
            require(obs["input"]==v and obs["model"]==model and obs["policy"]==FINGERPRINT
                    and obs["answer"]==b.fill.sha(data[k][1]),"Wrong pairing")
            scores[k] = obs["scores"]
        return {k:{a:scores[k+"_"+str(idx)] for a,idx in items.items()} for k,items in groups.items()}


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    data,groups = prepare(args)
    judges = {m:grade(args,m,data,groups) for m in MODELS}
    if args.save and (args.live or args.replay):
        b.fill.save(args.save,dict(version=LOCK,groups=groups,judges=judges))
