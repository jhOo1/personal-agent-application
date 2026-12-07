"""Select the draft minimizing mean cosine distance to independently sampled drafts."""
import math
import re
from collections import Counter


def features(answer):
    tokens=re.findall(r"[\w]+(?:['’-][\w]+)*",answer.casefold())
    return Counter(zip(tokens,tokens[1:]))


def similarity(left,right):
    norm=math.sqrt(sum(n*n for n in left.values())*sum(n*n for n in right.values()))
    return sum(n*right[k] for k,n in left.items())/norm if norm else 0.0


def select(draws):
    vectors=[features(a) for a in draws]
    return max(range(len(draws)),key=lambda i:sum(similarity(vectors[i],v) for j,v in enumerate(vectors) if i!=j))
