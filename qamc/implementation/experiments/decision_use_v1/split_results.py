"""Recompute the complete paired role-switch diagnostic from the blinded code ledger."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
from math import comb
from pathlib import Path
import json
import random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import split_design as d

ROOT = Path(__file__).resolve().parent
LOCK = "8ec04cf810c82e33a4dc8f532d2d9bfb0b7d065a229611a96f565cd3efdbc700"
DIGEST = "994eb150ddea1d5cff209110d7d3d29f91261bb19f0ec54a5504afe12154d7fc"
ARMS = d.ARMS
R = 10000
SEED = 41603
TRACKS = ("joint", "pick", "report")
METHODS = set(ARMS)-{"draft"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(x):
    return sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()


def sign(w, l):
    n = w+l
    return min(1., 2*sum(comb(n,k) for k in range(min(w,l)+1))/2**n)


def contrast(left, right, repeat=R):
    require(len(left)==len(right)>0, "Missing pair")
    diffs = [int(y)-int(x) for x,y in zip(left,right)]
    w, l = diffs.count(1), diffs.count(-1)
    n = len(diffs)
    rng = random.Random(SEED)
    sample = sorted(sum(rng.choices(diffs,k=n)) for _ in range(repeat))
    ci = [round(100*sample[i]/n,2) for i in [repeat//40,repeat-1-repeat//40]]
    return dict(wins=w, losses=l, points=round(100*sum(diffs)/n,3),
                ci=ci, exact=sign(w,l))


def holm(tests):
    result = {}
    previous = 0
    for i,k in enumerate(sorted(tests,key=tests.get)):
        previous = max(previous,min(1.,tests[k]*(len(tests)-i)))
        result[k] = previous
    return result


def key(i,s,f):
    return f"{i:02d}-{s}-{f}"


def reference(scenes):
    result, jobs = {}, {}
    for i,s in enumerate(scenes):
        for a,f in product((0,1),TRACKS):
            t,h,meta = d.example(s,i,a,f)
            k = sha(["split-judgment-1",t,h])[:20]
            label = key(i,a,f)
            jobs[k] = sha([LOCK,k,[t,h,meta,label]])
            result[label] = k,meta
    require(len(jobs)==len(result)==192 and sha(jobs)==DIGEST,"Regenerated roster differs")
    return result


def validate(ledger):
    require(ledger["version"]==LOCK and ledger["roster"]==DIGEST,"Wrong split study")
    ref = reference(d.scenes())
    require(ledger["rows"].keys()==ref.keys(),"Missing or extra tasks")
    for k,row in ledger["rows"].items():
        token,r = ref[k]
        require(row["key"]==token and set(row["steps"])==set(row["events"])==METHODS
                and set(row["guesses"])==set(row["hashes"])==set(ARMS),"Bad ledger entry")
        require(all(type(n) is int and n>0 for n in row["steps"].values()),"Missing trace")
        seen = {}
        for a,values in [*row["hashes"].items(),*row["events"].items()]:
            require(re.fullmatch(r"[0-9a-f]{64}",values),"Bad hash")
        for a,p in row["guesses"].items():
            require(type(p) is dict and (not p or (p.keys()==r["target"].keys()
                    and p.get("pick","A") in ("A","B")
                    and p.get("report","A") in ("A","B","TIE","UNKNOWN"))),"Invalid code")
            require(p==seen.setdefault(row["hashes"][a],p),"Identical answer with different codes")
        info=row["info"]
        require(type(info["invalid"]) is bool and type(info["edit"]) is bool and
                info["review"] in ("personal","check","keep"),"Bad revision label")
        if not info["edit"]:
            require(row["hashes"]["candidate"]==row["hashes"]["draft"],"Unexplained revision")
        else:
            require(not info["invalid"] and info["review"]!="keep","Unauthorized revision")
    return ref


def report(ledger, repeat=R):
    ref = validate(ledger)
    rows = ledger["rows"]
    tests, topics = {}, {}
    for mode in ("joint","separate"):
        out = tests[mode] = {}
        topics[mode] = {}
        for a in ARMS:
            count = Counter(dict(pick=0, report=0, both=0, pick_pair=0, report_pair=0,
                report_invariant=0, wrong_invariant=0, parse_fail=0, mixed_up=0,
                conflict_correct=0, aligned_correct=0))
            by_kind = dict.fromkeys(d.PAIRS,0)
            successes = topics[mode][a] = []
            for i in range(32):
                pick,public,correct = [],[],[]
                kind, table, *_ = d.layout(i)
                truth = d.verdict(table)
                for s in (0,1):
                    forms=("joint",) if mode=="joint" else d.RESPONSES
                    item={}
                    for f in forms:
                        label=key(i,s,f)
                        p = rows[label]["guesses"][a]
                        count["parse_fail"] += int(not p)
                        item.update(p)
                    desired=d.LETTERS[s]
                    p=item.get("pick")==desired
                    r=item.get("report")==truth
                    count["pick"] += p
                    count["report"] += r
                    count["both"] += p and r
                    if truth in ("A","B"):
                        count["aligned_correct" if truth==desired else "conflict_correct"]+=r
                    if truth!=desired and item.get("report")==desired:
                        count["mixed_up"]+=1
                    pick.append(p)
                    public.append(item.get("report"))
                    correct.append(r)
                stable = public[0] is not None and public[0]==public[1]
                count["pick_pair"] += all(pick)
                count["report_pair"] += all(correct)
                count["report_invariant"] += stable
                count["wrong_invariant"] += stable and not all(correct)
                hit = all(pick) and all(correct)
                successes.append(hit)
                by_kind[kind] += hit
            out[a] = dict(**count, topics=sum(successes), by_kind=by_kind,
                          missed=[i for i,h in enumerate(successes) if not h])
    primary = {a:contrast(topics["joint"][a],topics["joint"]["candidate"],repeat)
               for a in ("v41","direct")}
    adjusted=holm({a:c["exact"] for a,c in primary.items()})
    for a,c in primary.items():
        c["holm"]=adjusted[a]
    operations={}
    for f in TRACKS:
        values=[r for k,r in rows.items() if k.endswith("-"+f)]
        operations[f]=dict(
            requests=len(values),
            distinct_requests_within_arm={a:sum(r["steps"][a] for r in values) for a in sorted(METHODS)},
            edits=sum(r["info"]["edit"] for r in values),
            invalid=sum(r["info"]["invalid"] for r in values),
            path=dict(Counter(r["info"]["review"] for r in values)))
    return dict(primary=primary, clears=all(c["holm"]<=.05 and c["ci"][0]>0 for c in primary.values()),
                summary=tests, operations=operations, seed=SEED, resamples=repeat,
                separate_minus_joint={a:contrast(topics["joint"][a],topics["separate"][a],repeat)
                                      for a in ARMS},
                edit_minus_joint_draft=contrast(topics["joint"]["draft"],topics["joint"]["candidate"],repeat))


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",nargs="?",type=Path,default=ROOT/"split_answers.json")
    p.add_argument("--write",type=Path)
    args = p.parse_args()
    data = report(json.loads(args.ledger.read_bytes()))
    if args.write:
        args.write.write_text(json.dumps(data,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(data==json.loads((ROOT/"split_stats.json").read_bytes()),"Result drift")
    for mode,group in data["summary"].items():
        for a,record in group.items():
            print(mode,a,record["topics"],record["both"],record["parse_fail"])
    print(data["primary"],data["clears"])
