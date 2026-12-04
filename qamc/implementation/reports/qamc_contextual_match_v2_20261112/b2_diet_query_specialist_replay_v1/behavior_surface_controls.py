"""Compare the order-stable behavioral verdicts to three fixed surface rules."""
import json
import re
import unicodedata
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

here = Path(__file__).resolve().parent
runs = here.parents[2] / "runs" / here.parent.name
base = runs / "qamc_p_behavior_review_v1/private/first"
read = lambda p: json.loads(p.read_bytes())
keys = {r["item"]:r for r in read(base/"coordinator_key.json")}
verdicts = {r["item"]:r for r in read(here/"BEHAVIOR_READER_RESULTS.json")["rows"]}
cards = read(runs/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
assert len(keys) == len(verdicts) == 58


def grams(text):
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC",text).casefold())
    return {word[i:i+4] for word in words for i in range(len(word)-3)}


def pool(strings):
    return set().union(*(grams(s) for s in strings))


def density(answer, evidence):
    return Fraction(len(answer & evidence), max(len(answer), 1))


def compare(x,y):
    return "KEEP" if x>y else "EMPTY" if y>x else "tie"


rows=[]
for line in (base/"reviewer/pairs.jsonl").read_text().splitlines():
    v=json.loads(line)
    i=v["item"]
    key=keys[i]
    record=verdicts[i]
    c=cards[key["uid"]]
    assert v["task"]==c["task"] and v["sources"]==[m["text"] for m in c["sources"]]
    k,e=(v[next(x for x in ("X","Y") if key[x]==arm)] for arm in ("KEEP","EMPTY"))
    kg,eg=grams(k),grams(e)
    task=pool([v["task"]["query"],v["task"]["current_context"],*v["task"]["facts"]])
    evidence=pool(v["sources"])-task
    length=compare(len(k.strip()),len(e.strip()))
    copied=compare(density(kg,evidence),density(eg,evidence))
    # Alternate histories for identical current task fields, restricted to this exposed roster.
    others={frozenset(pool(m["text"] for m in b["sources"])-task)
            for b in cards.values() if b["domain"]=="RPEval" and b["task"]==c["task"]}
    others.discard(frozenset(evidence))
    other=set().union(*others)
    specific=evidence-other
    distinct=(compare(density(kg,specific),density(eg,specific)) if others and specific else "unavailable")
    rows.append(dict(item=i,group=record["group"],verdict=record["consensus"],length=length,
                     overlap=copied,distinct=distinct))
assert len(rows)==56
counts={}
for rule in ("length","overlap","distinct"):
    cross=defaultdict(Counter)
    for r in rows:
        cross[r["verdict"]][r[rule]]+=1
    counts[rule]=cross
counterexamples=[r for r in rows if r["verdict"]=="KEEP" and r["length"]=="EMPTY" and r["overlap"]=="EMPTY"]
print(json.dumps(dict(rows=rows,cross=counts,both_opposed=len(counterexamples),
                      groups_both_opposed=len({r["group"] for r in counterexamples})),indent=2))
