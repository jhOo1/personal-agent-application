"""Change only the decoder. Reuse all drafts, reviews and existing ratings."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import draft_link_run as first
from confirmation_results import require
from paired_jobs import b, wire, ask, options, FINGERPRINT, run_jobs, local_client
from qamc import draft_bundle

NAME = "draft-bundle-1"
LOCK = b.fill.sha([first.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                   for f in (draft_bundle.__file__,__file__)]])


def read(client, slot, view, records, draft):
    prompt,data = first.rule.inquiry(view,records,draft)
    raw = ask(client,slot+"/review","Review",wire(prompt,data,4096))
    try:
        return draft_bundle.parse(data,raw)
    except (TypeError,ValueError,KeyError):
        return None


class Fixed:
    def __init__(self, cache, client, key, draft):
        self.cache, self.client, self.key, self.draft = cache,client,key,draft

    def ask(self,slot,stage,request):
        if stage=="Review" or slot.startswith(self.key+"/draft"):
            return self.cache.ask(slot,stage,request)
        if stage=="PersistJudge" and request==self.draft:
            return self.cache.ask(slot,stage,request)
        if stage not in ("Write-exclusion","PersistJudge"):
            raise ValueError("Unexpected stage")
        return self.client.ask(slot,stage,request)


def main(args):
    cases,initial = first.prepare(args)
    cache = local_client(args.out)
    data = json.loads((args.out.parent/"draft_link.json").read_bytes())
    require(data["version"]==first.LOCK and set(data["rows"])==set(initial),"Incomplete parent")
    jobs,requests = {},{}
    for k,key in initial.items():
        saved = json.loads((args.out/first.NAME/(k+".json")).read_bytes())
        require(saved.pop("input")==key and saved.pop("policy")==FINGERPRINT,"Unmatched input")
        answers = saved.pop("answers")
        require(saved==data["rows"][k],"Different parent")
        if saved["valid"]:
            continue
        prompt,v,records,_,ref = cases[k]
        slot = first.NAME+"/"+k
        draft = first.retry_writer(cache,slot+"/draft","Write-exclusion",wire(prompt,v,8192))
        require(b.fill.sha(draft)==answers["draft"],"Stale draft")
        require(first.read(cache,slot,v,records,draft) is None,"Expected a rejected bundle")
        links = read(cache,slot,v,records,draft)
        jobs[k] = b.fill.sha([LOCK,key,links,answers])
        requests[k] = b.wires.judge_wire(ref,draft)
    print(LOCK,b.fill.sha(sorted(jobs)),len(jobs),flush=True)

    def work(client,k):
        fixed = Fixed(cache,client,first.NAME+"/"+k,requests[k])
        return first.evaluate(fixed,k,cases[k])

    with patch.object(first,"read",read):
        run_jobs(args,NAME,jobs,work)
    if args.save and (args.live or args.replay):
        updates = {}
        for key,digest in jobs.items():
            row = json.loads((args.out/NAME/(key+".json")).read_bytes())
            require(row.pop("input")==digest and row.pop("policy")==FINGERPRINT,"Unmatched output")
            row.pop("answers")
            require(row["scores"]["draft"]==data["rows"][key]["scores"]["draft"],"Changed draft")
            updates[key] = row
        b.fill.save(args.save,dict(version=LOCK,rows=updates))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
