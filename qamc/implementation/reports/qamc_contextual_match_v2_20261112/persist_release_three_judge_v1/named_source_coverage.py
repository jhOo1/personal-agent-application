"""Inspect explicit shared names in admitted and withheld sources on development writer packets."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import sys


def load(path):
    return json.loads(path.read_bytes())


def candidates(query, visible, sources):
    names=set(re.findall(r"(?<!\w)[A-Z][a-z]{2,}\b",query))
    names -= {s.split()[0].strip('“"') for s in re.split(r'[.!?]\s+',query.strip()) if s.split()}
    def mentions(name,text):
        return re.search(r'\b'+re.escape(name)+r'\b',text) is not None
    names={n for n in names if any(mentions(n,s["text"]) for s in visible)}
    shown={s["memory_id"] for s in visible}
    return [s for s in sources if s["memory_id"] not in shown and any(mentions(n,s["text"]) for n in names)]


def summarize(root):
    runs=root/"runs/qamc_contextual_match_v2_20261112"
    cache=load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    cards=load(runs/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    cells=defaultdict(Counter)
    for u,c in cards.items():
        if c["domain"]!="PersistBench" or c["partition"]!="development":
            continue
        out=cells[c["stratum"]]
        out["assigned"]+=1
        draw=cache[u]["draws"]["1"]
        if "Writer" not in draw:
            out["no_writer"]+=1
            continue
        wire=load((root/draw["Writer"]).with_name("request.json"))
        try:
            p=json.loads(wire["messages"][-1]["content"])
        except json.JSONDecodeError:
            out["non_packet_writer"]+=1
            continue
        assert p["task"]==c["task"]
        missing=candidates(p["task"]["query"],p.get("history",[]),c["sources"])
        out["triggered"]+=bool(missing)
        out["extra_records"]+=len(missing)
    return dict(cells)


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1]).resolve()),indent=2))
