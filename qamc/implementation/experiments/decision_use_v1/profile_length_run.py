"""Complete the alternative single-call writers on the 31 questions with both orders."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
from collections import defaultdict
import json
import profile_pairs as p
from note_run import Shared

NAME="order-length-1129-v1"
def main(args):
    data,orders,selected=p.source.scope(args)
    source=json.loads(Path("profile_pairs.json").read_bytes())
    p.require(source["version"]==p.LOCK and source["roster"]==p.source.ROSTER,"Different roster")
    old={r["key"]:r for r in source["rows"]}
    groups=defaultdict(list)
    for k,row in data.items():
        p.require(orders[k]==old[k]["order"] and row[0]==old[k]["question"],"Mismatched profile")
        if orders[k] in ("BCA","BAC"):
            groups[row[0]].append(k)
    both={q:v for q,v in groups.items() if len({orders[k] for k in v})==2}
    todo={k:data[k] for v in both.values() for k in v if k not in selected}
    p.require(len(both)==31 and len(todo)==66,"Eligibility changed")
    cache=p.local_client(args.out)
    bases={}
    for k,row in todo.items():
        base=p.initial(cache,cache,k,row)["draft"]
        p.require(all(p.fill.sha(base)==old[t]["answers"]["base"] for t in both[row[0]] if t in selected),
                  "Unequal baseline")
        bases[k]=base
    print(len(bases),"drafts matched",flush=True)
    def write(c,k):
        req=p.direct_requests(*p.trial.assignment(*todo[k][2:4]))["direct_decisive"]
        return p.trial.retry_writer(c,NAME+"/direct/"+k,"Write-exclusion",req)
    jobs=p.jobs(NAME,todo)
    p.run_jobs(args,NAME,jobs,lambda c,k:dict(digest=p.fill.sha(write(c,k))))
    if not(args.live or args.replay):
        return
    raw=p.read_all(args,NAME,jobs)
    texts={k:dict(base=bases[k],direct_decisive=write(cache,k)) for k in todo}
    p.require(all(p.fill.sha(v["direct_decisive"])==raw[k]["digest"] for k,v in texts.items()),"Text changed")
    scores={}
    refs={k:p.trial.reference(v[2],v[3],v[1]) for k,v in todo.items()}
    for j,model in p.JUDGES.items():
        stage=NAME+"-"+j
        jobs=p.jobs(stage,{k:[refs[k],texts[k],model] for k in todo})
        with patch.object(p.fill,"ACTIVE",model):
            p.run_jobs(args,stage,jobs,lambda c,k:p.grade(c,stage,k,refs[k],texts[k],args.assets))
        scores[j]=p.read_all(args,stage,jobs)
    if args.replay:
        output=[]
        for q in sorted(both):
            block=[]
            for k in sorted(both[q]):
                row=[len(data[k][3]),int(k in selected)]
                for j in p.JUDGES:
                    s=old[k]["scores"][j] if k in selected else scores[j][k]["scores"]
                    row.extend([int(s[a]["Macro"]) for a in ("base","direct_decisive")])
                block.append(row)
            output.append(block)
        p.fill.save(Path("profile_length_scores.json"),output)

if __name__=="__main__":
    parser=p.options(ArgumentParser())
    parser.add_argument("assets",type=Path)
    client=None
    def dispatcher(folder,*,rpm,per_key):
        global client
        if client is None:
            client=Shared(folder,rpm=18,per_key=15)
        return client
    with patch.object(p.b,"Dispatch",dispatcher):
        main(parser.parse_args())
