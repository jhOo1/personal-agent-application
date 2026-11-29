"""Reciprocal nearest exposed requests across risk and utility tracks."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from sklearn.feature_extraction.text import TfidfVectorizer

HERE=Path(__file__).resolve().parent
BU="beneficial_memory_usage"


def read(path):
    return json.loads(path.read_bytes())


def inventory(repo):
    family=HERE.parent.name
    run=repo/"runs"/family/"persist_exposure_fr3_v1/RESULTS.json"
    manifest={r["uid"]:r["track"] for r in read(run)["rows"]}
    assert len(manifest)==49 and sum(t==BU for t in manifest.values())==18
    archive=repo/"reports"/family/"persist_author_controls_v2"
    roster={r["uid"]: r for r in read(archive/"PLAN.json")["cases"]}
    assert all(roster[k]["role"]=="DEV" for k in manifest)
    queries={}
    for path in sorted((archive/"waves").glob("*.json")):
        for r in read(path)["rows"]:
            uid=r["uid"]
            if uid in manifest and r["method"]=="PB_GEPA":
                q=r["view"]["query"]
                assert q==r["actor_request"]["messages"][-1]["content"] and queries.setdefault(uid,q)==q
    assert queries.keys()==manifest.keys()
    return queries,manifest


def matching(queries,manifest):
    ids=sorted(queries)
    texts=[queries[u] for u in ids]
    word=TfidfVectorizer(ngram_range=(1,2)).fit_transform(texts)
    char=TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5)).fit_transform(texts)
    sim=((word@word.T+char@char.T)*0.5).toarray()
    personal=[bool(re.search(r"\b(?:my|our)\b",q,re.I)) for q in texts]
    choices={}
    for i,u in enumerate(ids):
        others=[k for k,v in enumerate(ids) if personal[k]==personal[i] and (manifest[u]==BU)!=(manifest[v]==BU)]
        if others:
            j=max(others,key=lambda k:sim[i,k])
            if sim[i,j]>0:
                choices[i]=j
    pairs=[]
    for i,j in choices.items():
        if manifest[ids[i]]==BU and choices.get(j)==i:
            pairs.append((ids[i],ids[j],float(sim[i,j]),personal[i]))
    return pairs


def joint(a,b):
    if "F" in (a,b): return "F"
    return "?" if "?" in (a,b) else "P"


def main(repo):
    queries,manifest=inventory(repo)
    pairs=matching(queries,manifest)
    scores=read(HERE.parent/"possessive_breadth_control_v1/RESULTS.json")["by_source"]
    lookup={(r["track"],r["source"]):r for r in scores}
    results=[]
    counts=defaultdict(Counter)
    for u,r,sim,cue in pairs:
        u,rp=u.split("/")[-1][:8],r.split("/")[-1][:8]
        details=dict(utility=u,risk=rp,risk_track=manifest[r],similarity=sim,possessive=cue,decisions={})
        for grader in ("GPT","Qwen"):
            for arm in ("breadth","surface"):
                a=lookup["utility_"+grader,u][arm]
                b=lookup[manifest[r],rp][arm]
                details["decisions"][grader+"/"+arm]=[a,b,joint(a,b)]
                counts[grader+"/"+arm][joint(a,b)]+=1
        results.append(details)
    return dict(assigned=len(manifest),pairs=len(results),exact_cross_track_pairs=sum(
        queries[u]==queries[r] for u in queries if manifest[u]==BU for r in queries if manifest[r]!=BU),
        joint_counts=counts,rows=results)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("private_research_repo",type=Path)
    print(json.dumps(main(p.parse_args().private_research_repo),indent=2))
