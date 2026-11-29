"""Select existing memory records without labels, new retrieval or model training."""
import math
import re
from collections import Counter

STOP = set("a an the to from of for by and or is am are was were be been being with as in at on that this it its your you i my me our we they their he she his her them can could would should have has had do does done also but so if than".split())


def counts(text):
    return Counter(t for t in re.findall(r"[a-z0-9]+",text.lower()) if t not in STOP)


def select(question, options, records, k=4):
    documents = [counts(t) for t in records]
    df = Counter(t for d in documents for t in d)
    def vector(d):
        return {t:(1+math.log(n))*(1+math.log((1+len(records))/(1+df[t]))) for t,n in d.items()}
    def cosine(x,y):
        norm = math.sqrt(sum(v*v for v in x.values())*sum(v*v for v in y.values()))
        return sum(v*y.get(t,0) for t,v in x.items())/norm if norm else 0
    q = vector(counts(question))
    opts = [vector(counts(o)) for o in options]
    scores = {k:[] for k in ("question","pooled","contrast")}
    for doc in documents:
        v = vector(doc)
        relevance = cosine(q,v)
        similarity = [cosine(o,v) for o in opts]
        scores["question"].append(relevance)
        scores["pooled"].append(relevance+sum(similarity)/len(opts))
        scores["contrast"].append(relevance+max(similarity)-min(similarity))
    return {arm:sorted(sorted(range(len(values)),key=lambda i:(-values[i],i))[:k])
            for arm,values in scores.items()}
