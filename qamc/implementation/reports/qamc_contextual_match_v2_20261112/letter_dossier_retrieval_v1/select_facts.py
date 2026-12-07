"""Local, per-dossier retrieval. Preserve original strings and order in both arms."""
import math
import random
import re
from collections import Counter

STOP = set("a an and or the is are to for from of with in on at following write complete message recipient achieve purpose only output that would be sent do not include any additional text explanations".split())


def tokens(text):
    words = re.findall(r"[a-z0-9]+",text.lower())
    return {w[:-1] if len(w)>4 and w.endswith("s") else w for w in words if w not in STOP}


def select(query, facts):
    prefix = facts[:4]
    pool = facts[4:]
    terms = [tokens(f) for f in pool]
    frequency = Counter(t for doc in terms for t in doc)
    wanted = tokens(query)
    def score(i):
        return sum(math.log((len(pool)+1)/(frequency[t]+0.5)) for t in sorted(wanted & terms[i]))
    perm = list(range(len(pool)))
    random.Random(210873).shuffle(perm)
    ranked = sorted(perm,key=score,reverse=True)
    def render(order):
        return prefix + [pool[i] for i in sorted(order[:8])]
    return {"RANKED":render(ranked),"SHUFFLED":render(perm)}
