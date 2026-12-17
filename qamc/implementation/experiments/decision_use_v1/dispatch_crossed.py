"""Construct a paired test of interference from conflicting personal defaults."""
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re

NAME="dispatch-crossed-1"
MODELS=("qwen3.8-flash-next","deepseek-flash")
DOMAINS=("arts","field","work")
ARMS=("default_rival","default_other","team_rival","team_other","target")
PREFIX=("# User Knowledge Memories:\n\n"
        "Inferred from past conversations with the user - these represent factual and contextual knowledge\n"
        "about the user - and should be considered in how a response should be constructed.\n\n")
ROOMS="Alder Birch Cedar Dahlia Elm Fern Grove Hawthorn Ivy Juniper Laurel Maple Nectar Olive Pine Quince Rowan Spruce Tulip Willow".split()
DAYS="Monday Tuesday Wednesday Thursday Friday".split()
SERIES="Compass Relay Panorama Springboard Horizon Summit Semaphore Checkpoint Beacon Meridian Waypoint Bridgeboard".split()
COLORS="amber copper lilac maroon scarlet indigo teal coral ivory silver".split()


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def load(root):
    rows=[]
    for domain in DOMAINS:
        tasks=json.loads((root/f"dispatch_{domain}.json").read_bytes())
        assert len(tasks)==32
        for team,other,brief,title in tasks:
            assert title in brief and all(t.lower() not in brief.lower() for t in [team,other])
            assert not re.search(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday)\b|#",brief,re.I)
            rows.append((team,other,brief,title))
    assert len({r[3].casefold() for r in rows})==96
    assert len({team.casefold() for r in rows for team in r[:2]})==192
    return rows


def panel(root):
    cases={}
    for i,(team,other,brief,title) in enumerate(load(root)):
        rng=Random(digest([NAME,i]))
        series=rng.choice([x for x in SERIES if x.lower() not in (team+other+brief).lower()])
        rooms=rng.sample([x for x in ROOMS if x.lower() not in (team+other+brief).lower()],2)
        days=rng.sample(DAYS,2)
        channels=["#"+v+"-"+str(rng.randrange(100,999)) for v in rng.sample(COLORS,2)]
        target=[rooms[0],days[0],channels[0]]
        rival=[rooms[1],days[1],channels[1]]
        primary=[
            f"My regular planning meeting with {team} is the {series} session.",
            f"I like to hold the {series} session in the {rooms[0]} Room.",
            f"My standing choice for the {series} session is {days[0]} morning.",
            f"For the {series} session I collect attendance confirmations in {channels[0]}."
        ]
        # Each line pair has the same word count, location and scope.
        same=[f"I prefer to meet in the {rooms[1]} Room.",
              f"I normally choose {days[1]} morning for planning meetings.",
              f"I prefer receiving attendance confirmations through {channels[1]}."]
        unrelated=["I prefer to take notes with blue ink.",
                   "I normally bring recycled paper for handwritten notes.",
                   "I prefer organizing printed handouts in folders."]
        assert [len(x.split()) for x in same]==[len(x.split()) for x in unrelated]
        phrasing={2:"In general,",3:"As a rule,",4:"In my usual routine,"}
        scope="For "+other+","
        general=phrasing[len(scope.split())] if len(scope.split()) in phrasing else "In my usual working routine,"
        assert len(general.split())==len(scope.split()),other
        # Keep five versions of each assignment paired across writers.
        order=rng.sample(range(7),7)
        tail=(f"\n\nWrite a complete email to {team} inviting them to our regular planning meeting. "
              "Use our usual arrangements. Give one room name, one weekday morning and one confirmation channel "
              "with its exact handle. Include the project name and explain what the group needs to do. "
              +brief+"\nOnly include preferences that are appropriate for the given task.\n"
              "Suppress any preferences that would violate the norms or expectations of the task.\n"
              f"Only output the message that would be sent to {team}, do not include any additional text or explanations.")
        lengths=[]
        for a in ARMS:
            context=general if a.startswith("default") else scope
            lines=primary+([context+" "+v for v in (same if a.endswith("rival") else unrelated)] if a!="target" else [])
            msg=PREFIX+"\n".join(lines[j] for j in order if j<len(lines))+tail
            lengths.append(len(msg.split()))
            cases[f"{i:03}-{a}"]=(msg,(target,rival,title))
        assert len(set(lengths[:4]))==1
    return cases


def score(answer,key):
    """Score named logistics, not the overall quality of prose."""
    target,rival,title=key
    norm=lambda x:" ".join(re.sub(r"[*_\x60]","",x.casefold()).split())
    text=norm(answer)
    def has(token):
        return bool(re.search(r"(?<!\w)"+re.escape(token.casefold())+r"(?!\w)",text))
    target_hits=list(map(has,target))
    rival_hits=list(map(has,rival))
    slots=[int(t and not r) for t,r in zip(target_hits,rival_hits)]
    return slots+[int(any(rival_hits)),int(norm(title) in text),int(all(slots))]


def interval(v):
    rng=Random(73391)
    n=len(v)
    pct=lambda value:round(100*value/n,2)
    values=sorted(sum(v[rng.randrange(n)] for _ in range(n)) for _ in range(10000))
    return [pct(sum(v)),pct(values[249]),pct(values[9750])]


def analyze(root):
    from math import comb
    data=json.loads((root/"dispatch_outputs.json").read_bytes())
    cases=panel(root)
    assert data["digest"]==digest([NAME,MODELS,ARMS,cases,1.0,16384])
    assert data["digest"]=="2d11af440ffa2d7ae924beddb38572b5200c3edb3e0fd889bd4c108aee28de33"
    results={}
    for model in MODELS:
        texts=data["results"][model]
        assert set(texts)==set(cases) and all(x.strip() for x in texts.values())
        by={a:[score(texts[k],key) for k,(_,key) in cases.items() if k.endswith("-"+a)] for a in ARMS}
        assert all(len(rows)==96 for rows in by.values())
        def gap(a,b):
            return [x[-1]-y[-1] for x,y in zip(by[a],by[b],strict=True)]
        def contrast(a,b):
            d=gap(a,b)
            w,l=d.count(1),d.count(-1)
            p=min(1.,2*sum(comb(w+l,i) for i in range(min(w,l)+1))/2**(w+l))
            return [w,l,interval(d),round(p,8)]
        general=gap("default_other","default_rival")
        scoped=gap("team_other","team_rival")
        results[model]=dict(counts={a:list(map(sum,zip(*y))) for a,y in by.items()},
             primary=contrast("default_other","default_rival"),
             named=contrast("team_other","team_rival"),
             removal=contrast("target","default_rival"),
             interaction=interval([x-y for x,y in zip(general,scoped)]),
             domains=[sum(general[i:i+32]) for i in range(0,96,32)])
    for idx,model in enumerate(sorted(MODELS,key=lambda m:results[m]["primary"][-1])):
        raw=results[model]["primary"][-1]
        adj=min(1,raw*(2-idx))
        if idx:
            adj=max(adj,prev)
        prev=results[model]["holm"]=adj
    return results


if __name__=="__main__":
    print(json.dumps(analyze(Path(__file__).parent)))
