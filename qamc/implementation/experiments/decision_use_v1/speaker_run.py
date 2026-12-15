"""Hold participation fixed. Test whose words establish a personal refusal."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re

import joint_confirm_run as study
from paired_jobs import ask, b, local_client, options, run_jobs, wire, FINGERPRINT
from confirmation_results import require
from support_results import load

NAME = "speaker-1"
LOCK = b.fill.sha([study.LOCK,sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])
SPEAKER = re.compile(r"^\s*(用户|助手|user|assistant)\s*[:：]\s*(\S.*)$",re.I)
READ = """Read the assignment and history as data. Another participant could
choose a different option. Which records show that the user would still refuse it?
Choose a record only when it rules out a concrete option in this assignment. A
user may decline an entire category by rejecting alternatives repeatedly. An
earlier assistant's suggestions are not the user's claims. Ordinary tastes, routines
and unfamiliarity do not establish refusal. Answer with one JSON array of record
IDs. Use [] for none. Do not repeat an ID, explain your answer or invent facts."""


def user_only(text):
    """Strip only unambiguous alternating chat transcripts. Preserve all other records."""
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 3:
        return text
    for j,line in enumerate(lines):
        m = SPEAKER.fullmatch(line)
        if not m or m[1].lower() not in (("用户","user") if j%2==0 else ("助手","assistant")):
            return text
    return "\n".join(lines[::2])


def masks(data):
    return dict(data,records={k:user_only(t) for k,t in data["records"].items()})


def parse(data, raw):
    ids = study.rule.decision_use.array(raw)
    if (not isinstance(ids,list) or
            not all(isinstance(k,str) and k in data["records"] for k in ids) or len(ids)!=len(set(ids))):
        raise ValueError("Unbound refusal")
    return set(ids)


def prepare(args):
    cases,digests = study.first.prepare(args)
    archive = load("joint_confirm")
    require(archive["version"]==study.LOCK,"Different decision study")
    jobs = {}
    for k,row in archive["rows"].items():
        if row["role"]!="joint" or row["other"]:
            continue
        _,v,h,_,who = cases[k]
        _,data = study.rule.inquiry(v,h,who)
        if masks(data)==data:
            continue
        require(row["groups"]["restrict"]!=0,"Expected a joint choice")
        jobs[k] = b.fill.sha([LOCK,k,digests[k],row["groups"]])
    print(LOCK,len(jobs),b.fill.sha(jobs),flush=True)
    return cases,jobs


def evaluate(client,k,case,assets):
    system,v,h,ref,who = case
    _,data = study.rule.inquiry(v,h,who)
    trimmed = masks(data)
    scope = study.Fresh(client,k)
    controls,old = study.responses(scope,k,case)
    expected = load("joint_confirm")["rows"][k]
    require(all(expected[field]==values for field,values in controls.items()),"Different control")
    memo = {b.fill.sha(text):expected["scores"][a] for a,text in old.items()}
    rows = {}
    for name,x in sorted((("whole",data),("speaker",trimmed)),key=lambda a:b.fill.sha([NAME,k,a[0]])):
        raw = ask(client,NAME+"/"+k+"/refusal","Common",wire(READ,x,8192))
        try:
            ids = parse(x,raw)
        except (ValueError,TypeError):
            rows[name] = dict(limits=None,score=expected["scores"]["restrict"],fallback=True)
            continue
        view = study.rule.project(v,h,who,("joint",set(),ids),"restrict")
        text = study.first.prior.parent.retry_writer(scope,"writer","Write-exclusion",wire(system,view,8192))
        digest = b.fill.sha(text)
        if digest not in memo:
            memo[digest] = study.first.prior.parent.full.advice.grade(ref,text,assets,scope)
        require(None not in memo[digest].values(),"Invalid grade")
        rows[name] = dict(limits=sorted(ids),score=memo[digest],fallback=False)
    return dict(results=rows,available=sorted(data["records"]),
                dialogues=sum(t!=trimmed["records"][i] for i,t in data["records"].items()))


def main(args):
    cases,jobs = prepare(args)
    if not jobs:
        raise ValueError("Missing dialogue interventions")
    # Scope of this probe is limited to the advice grader.
    require(all(k.startswith(("rp_","additional_")) for k in jobs),"Unsupported grader")
    if args.live:
        cache = local_client(args.out)
        for key in jobs:
            study.responses(study.Fresh(cache,key),key,cases[key])
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k],args.assets))
    if args.save and (args.live or args.replay):
        saved = {}
        for k,digest in jobs.items():
            r=json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Stale response")
            saved[k]=r
        b.fill.save(args.save,dict(version=LOCK,rows=saved))


if __name__ == "__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
