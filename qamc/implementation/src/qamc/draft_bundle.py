"""Recover a complete list of candidate triples and validate each link independently."""
import json
from qamc import draft_link


def triples(text):
    """Accept an array, a single triple, or a sequence of comma/newline-separated triples."""
    src = text.strip()
    if src.startswith("```") and src.endswith("```") and "\n" in src:
        src = src.split("\n",1)[1][:-3].strip()
    if not src:
        raise ValueError("Empty receipt")
    decoder = json.JSONDecoder()
    seq = []
    while src:
        entry,end = decoder.raw_decode(src)
        if not isinstance(entry,list):
            raise ValueError("Not a list")
        seq.append(entry)
        tail = src[end:]
        src = tail.lstrip()
        if src.startswith(","):
            src = src[1:].lstrip()
            if not src:
                raise ValueError("Trailing comma")
        elif src and "\n" not in tail[:len(tail)-len(src)]:
            raise ValueError("Expected comma or line break")
    if len(seq)==1 and all(isinstance(x,list) for x in seq[0]):
        seq = seq[0]
    if not 0<len(seq)<=4 or any(len(x)!=3 or not isinstance(x[0],str) or
                                not isinstance(x[1],str) or not isinstance(x[2],list) for x in seq):
        raise ValueError("Unknown shape")
    return seq


def parse(data, text):
    try:
        return draft_link.parse(data,text)
    except (TypeError,ValueError,KeyError):
        pass
    rows = triples(text)
    good = []
    for row in rows:
        try:
            draft_link.parse(data,json.dumps([row]))
        except (TypeError,ValueError,KeyError):
            continue
        good.append(row)
    if not good:
        raise ValueError("No anchored link")
    return draft_link.parse(data,json.dumps(good))
