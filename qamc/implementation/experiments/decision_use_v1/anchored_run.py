"""Run the fixed revision rule on the actual archived candidate texts."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import revision_archive as archive
from paired_jobs import b, wire, run_jobs, options, FINGERPRINT, validated
from confirmation_results import require

rev = archive.frozen
NAME = "fixed-delivery-revision-1"
SOURCE = "220fb7e9105d840a148f4df2fc9279e0e2efeb6c84c54a03b0c2679bb7d6c0b5"
LOCK = b.fill.sha([rev.LOCK,SOURCE,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                  for f in (archive.__file__,__file__)]])
EDITORS = ("existing","flat","linked")
ARMS = ("draft",*EDITORS)


class FixedDraft:
    """Substitute only the verified writer return in an otherwise fresh review."""
    def __init__(self,client,key,draft,request):
        self.client,self.draft,self.request = client,draft,request
        self.source = rev.NAME+"/"+key+"/"
        self.dest = NAME+"/"+key+"/"

    def ask(self,slot,stage,req):
        require(slot.startswith(self.source),"Wrong review scope")
        suffix = slot.removeprefix(self.source)
        if suffix=="draft":
            require(req==self.request and stage=="Write-exclusion","Invalid draft reconstruction")
            return self.draft
        require(stage=="Review" and suffix in ("review","independent"),"Unexpected reader")
        return self.client.ask(self.dest+suffix,stage,req)


def prepare(args):
    cases,roster = rev.first.prepare(args)
    original = archive.originals(args,roster,cases)
    require(b.fill.sha(original)==SOURCE,"Different original deliveries")
    jobs = {k:b.fill.sha([LOCK,k,roster[k],original[k]])
            for k in sorted(roster,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),flush=True)
    return cases,original,jobs


def plan(client,key,case,draft):
    system,view,records,_,_ = case
    source = FixedDraft(client,key,draft,wire(system,view,8192))
    info,untouched,links = rev.check(source,key,case)
    require(untouched==draft,"Different draft")
    exposed = rev.rule.permission.visible(view)
    retained = rev.rule.permission.sources(links) & exposed
    info["retained"] = len(retained)
    specs = {}
    if info["edit"]:
        edit = rev.first.rule.project
        prompt,flat = edit(view,records,draft,links,"flat")
        subset = {k:t for k,t in flat["records"].items() if k in retained}
        specs["existing"] = wire(prompt,dict(flat,records=subset),8192)
        specs["flat"] = wire(prompt,flat,8192)
        specs["linked"] = wire(*edit(view,records,draft,links,"linked"),8192)
        require((specs["existing"]==specs["flat"])==(len(retained)==info["selected"]),
                "Failed to isolate new records")
    return info,specs


def deliveries(client,key,case,draft):
    info,specs = plan(client,key,case,draft)
    texts = dict.fromkeys(ARMS,draft)
    generated = {}
    for arm in sorted(specs,key=lambda a:b.fill.sha([NAME,key,"order",a])):
        req = specs[arm]
        h = b.fill.sha(req)
        if h not in generated:
            generated[h] = rev.first.retry_writer(client,NAME+"/"+key+"/edit","Write-exclusion",req)
        texts[arm] = generated[h]
    return info,texts


def evaluate(client,key,case,original):
    draft,rating = original
    info,texts = deliveries(client,key,case,draft)
    hashes = {a:b.fill.sha(t) for a,t in texts.items()}
    ref = case[4]
    grades = {hashes["draft"]:rating}
    for a in sorted(EDITORS,key=lambda a:b.fill.sha([NAME,key,"grade",a])):
        if hashes[a] not in grades:
            req = b.wires.judge_wire(ref,texts[a])
            grades[hashes[a]] = validated(client,NAME+"/"+key+"/grade","PersistJudge",req,
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
    require(None not in grades.values(),"Unsettled review")
    groups = list(dict.fromkeys(hashes.values()))
    return dict(info,answers=hashes,scores={a:grades[h] for a,h in hashes.items()},
                groups={a:groups.index(h) for a,h in hashes.items()})


def main(args):
    cases,original,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k],original[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            r = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Stale outcome")
            r.pop("answers")
            rows[k] = r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
