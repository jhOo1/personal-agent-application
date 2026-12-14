"""Two additional graders on the exact four drafts for each strict trigger."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import json
import os
from unittest.mock import patch

import intent_run as trial
from paired_jobs import b, local_client, options, run_jobs, FINGERPRINT
from confirmation_results import require
from support_results import load
from intent_results import prepare as check, LOCK as PARENT

MODELS = ("glm-5.3-flash","deepseek-flash")
ARMS = ("v41","strict","plan","flat")
PREFIX = "intent-judge-1-"
LOCK = b.fill.sha([trial.LOCK, sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve()/"token-cache")
    require(PARENT == trial.LOCK, "Changed generator")
    client = local_client(args.out)
    cases, _ = trial.sampler.sample(args.assets/"rp.zip")
    require(trial.sampler.rank(cases)==trial.DIGEST,"Wrong roster")
    rows = check(load("intent"),load("intent_meta"))
    labels = {r["label"]:r for r in rows if r["groups"]["strict"] != 0}
    require(len(labels)==15,"Wrong triggers")
    data = {}
    for label,r in labels.items():
        q,role,t,h = cases[label]
        private = json.loads((args.out/trial.NAME/(label+".json")).read_bytes())
        require(private["input"]==b.fill.sha([trial.LOCK,label,cases[label]]) and
                private["policy"]==FINGERPRINT,"Changed inputs")
        drafts,groups,order,action = trial.generate(trial.Trial(client,label),label,*trial.assignment(t,h))
        require((q,role,action,order)==(r["question"],r["role"],r["action"],r["order"]),
                "Wrong pairing")
        for arm in ARMS:
            text = drafts[groups[arm]]
            require(private["answers"][arm] == b.fill.sha(text) and
                    private["scores"][arm] == r["scores"][arm], "Changed response")
            data[label+"_"+arm] = (trial.reference(t,h,role),text)
    return data


def grade(args,model,data):
    name = PREFIX+model
    jobs = {k:b.fill.sha([LOCK, model, k, data[k]])
            for k in sorted(data,key=lambda k:b.fill.sha([name,k]))}

    class Scorer:
        def __init__(self, client):
            self.client = client

        def ask(self, slot, stage, req):
            require(stage in ("DetailedJudge","JudgeField") and req["model"]==b.fill.SOURCE,
                    "Unexpected generation")
            return self.client.ask(name+"/"+slot,stage,req)

    def evaluate(c,label):
        ref,text = data[label]
        scores = trial.previous.prior.advice.grade(ref,text,args.assets,Scorer(c))
        require(None not in scores.values(), "Incomplete rubric")
        return dict(model=model,scores=scores,answer=b.fill.sha(text))

    with patch.object(b.fill,"ACTIVE",model):
        run_jobs(args,name,jobs,evaluate)
    results = {}
    if args.live or args.replay:
        for key,digest in jobs.items():
            row = json.loads((args.out/name/(key+".json")).read_bytes())
            require(row["input"]==digest and row["policy"]==FINGERPRINT and row["model"]==model
                    and row["answer"]==b.fill.sha(data[key][1]),"Wrong grade")
            label,arm = key.split("_")
            results.setdefault(label,{})[arm] = row["scores"]
    return results


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    data = prepare(args)
    print(LOCK,len(data),flush=True)
    scores = {m:grade(args,m,data) for m in MODELS}
    if args.save and (args.live or args.replay):
        b.fill.save(args.save,dict(version=LOCK,judges=scores))
