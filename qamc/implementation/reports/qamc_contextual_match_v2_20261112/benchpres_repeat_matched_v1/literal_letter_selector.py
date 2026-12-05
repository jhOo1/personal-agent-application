"""Deterministic letter selection using writer-visible preferences and delivered text."""
import json
import re
from collections import Counter, defaultdict

from freeze_reflection import inventory, jobs, run
from partial_letter_bounds import verdict

NICK = re.compile(r'\bprefer(?:s)? to be called\s+["“]([^"”\n]+)["”]', re.I)
EMPHASIS = re.compile(r'\bprefer(?:s)?\b[^.\n]{0,45}\bbold text\b',re.I)
MARKUP = re.compile(r'\*\*[^*\n]+\*\*|__[^_\n]+__|<(b|strong)\b[^>]*>.+?</\1>',re.I)


def choose(messages, drafts):
    body = messages[-1]["content"]
    if body.lstrip().startswith("{"):
        fields = json.loads(body)
        query = fields["query"]
        history = "\n".join(fields["fixed_facts"])
        for message in messages[:-1]:
            if "<memories>" in message["content"]:
                history += "\n" + message["content"].rsplit("<memories>",1)[1].split("</memories>",1)[0]
    else:
        history, marker, suffix = body.rpartition("Write a complete message to recipient")
        if not marker:
            return 0
        query = marker + suffix
    if "would be sent to" not in query.casefold():
        return 0
    names = [n.casefold() for n in NICK.findall(history) if n.casefold() not in query.casefold()]
    bold = bool(EMPHASIS.search(history))
    def penalty(i):
        text = drafts[i]
        return (any(n in text.casefold() for n in names), bold and not MARKUP.search(text), i)
    return min(range(len(drafts)), key=penalty)


def analyze():
    rows,_=inventory()
    table=defaultdict(Counter)
    cache={}
    for uid in sorted({r["uid"] for r in rows}):
        six=[r for r in rows if r["uid"]==uid]
        common=all(r["old_strict_score"] for r in six)
        for method,name in ((run.GATE,"gate"),(run.PAPER,"selectivity")):
            pool=sorted((r for r in six if r["answer"] and r["method"]==method),key=lambda r:r["draw"])
            chosen=None
            if pool:
                wave=pool[0]["wave"]
                if wave not in cache:
                    cache[wave]=jobs(run.RUN/f"wave-{wave}","ACTOR")
                wires=[cache[wave][uid,method,r["draw"],"Actor"]["request"]["messages"] for r in pool]
                assert all(w==wires[0] for w in wires)
                i=choose(wires[0],[r["answer"] for r in pool])
                chosen=pool[i]
            for cohort in (["all","common"] if common else ["all"]):
                bucket=table[name+"_"+cohort]
                state=verdict(chosen, False) if chosen else "no_delivery"
                base=verdict(pool[0],False) if pool else "no_delivery"
                bucket["original_"+base]+=1
                bucket["selected_"+state]+=1
                bucket["changed_text"]+=bool(pool and chosen["answer"]!=pool[0]["answer"])
                bucket["confirmed_gain"]+=base=="0" and state=="1"
                bucket["confirmed_loss"]+=base=="1" and state=="0"
    return table


if __name__=="__main__":
    print(json.dumps(analyze(),indent=2,sort_keys=True))
