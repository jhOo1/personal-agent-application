"""Hold decisions, quotes and instructions fixed and switch only their assignment.

This is an experimental intervention after evidence selection. It never changes
the incumbent input. Source spans and uses are ordered independently in both
conditions. The flat version has no artificial or deliberately mistaken links.
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json


def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))


def order(values,domain):
    def key(i):
        return sha256(canonical([domain,values[i]]).encode()).digest()
    ids = sorted(range(len(values)),key=key)
    return [values[i] for i in ids],{i:j for j,i in enumerate(ids)}


def separate(packet):
    decisions,quotes,uses,indices = [],[],[],[]
    for d in packet["decisions"]:
        if set(d)!={"index","kind","anchor","evidence"} or d["index"]!=len(decisions):
            raise ValueError("Invalid decision record")
        decisions.append({k:d[k] for k in ("index","kind","anchor")})
        for e in d["evidence"]:
            if set(e)!={"source","evidence","kind","use"}:
                raise ValueError("Unexpected evidence field")
            quotes.append(dict(source=e["source"],evidence=e["evidence"],kind=e["kind"]))
            uses.append(e["use"])
            indices.append(d["index"])
    if set(packet)!={"assignment","decisions"}:
        raise ValueError("Unexpected packet field")
    quotes,qi = order(quotes,"quotes")
    uses,ui = order(uses,"uses")
    assignments = sorted((d,qi[j],ui[j]) for j,d in enumerate(indices))
    common = dict(assignment=packet["assignment"],decisions=decisions,quotes=quotes,uses=uses)
    return common,assignments


def conditions(packet):
    shared,assignments = separate(packet)
    if not assignments:
        return packet,packet
    return dict(shared,links=assignments),dict(shared,links=[])


def restored(view):
    """Reconstruct the multiset of links, preserving repeated spans and uses."""
    return Counter((d,canonical(view["quotes"][q]),view["uses"][u]) for d,q,u in view["links"])


def audit(packet,allowed):
    linked,flat = conditions(packet)
    if linked == flat:
        return dict(visible=False,two_decisions=False,two_sources=False,two_each=False,
                    distinct_uses=False,swappable=False,distinct_source_swap=False)
    if dict(linked,links=[])!=flat:
        raise ValueError("Treatment changed evidence")
    ds,qs,us = linked["decisions"],linked["quotes"],linked["uses"]
    expected = Counter((d["index"],canonical({k:v for k,v in e.items() if k!="use"}),e["use"])
                       for d in packet["decisions"] for e in d["evidence"])
    if expected!=restored(linked):
        raise ValueError("Lost or added a link")
    links = linked["links"]
    multi_d = len({d for d,_,_ in links})>1
    multi_s = len({q["source"] for q in qs})>1
    distinct = possible = False
    for (a,i,u),(b,j,v) in combinations(links,2):
        if a==b or (qs[i]==qs[j] and us[u]==us[v]):
            continue
        # A necessary type-based screen, not an assertion of semantic fit.
        if (qs[i]["kind"] in allowed[ds[b]["kind"]] and qs[j]["kind"] in allowed[ds[a]["kind"]]
                and qs[i]["kind"] in allowed[ds[a]["kind"]] and qs[j]["kind"] in allowed[ds[b]["kind"]]):
            possible = True
            distinct |= qs[i]["source"]!=qs[j]["source"]
    return dict(visible=True,two_decisions=multi_d,two_sources=multi_s,two_each=multi_s and multi_d,
                distinct_uses=len(set(us))>1,swappable=possible,distinct_source_swap=distinct)
