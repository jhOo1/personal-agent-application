"""Paired development grades for the actual scheduled runtime."""
from collections import Counter,defaultdict
from contextlib import redirect_stdout
from pathlib import Path
from runpy import run_path
import io
import json
import sys

here = Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    run = run_path(str(here/"reach.py"))
old, new, cards, root = (run[k] for k in ("old","new","cards","ROOT"))
read = run["read"]
grades = read(here.parent/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
indexed = {}
for r in grades:
    key = r["task"],r["task_history"]
    if key in indexed:
        assert indexed[key]["scores"]["old"]==r["scores"]["old"]
    indexed[key]=r
families, histories, fresh = {}, {}, {}
pilot_groups=set()
waves=defaultdict(Counter)
for i,folder in enumerate((here.name,"dominant_packet_remainder_v1")):
    private=root/folder/"private"
    manifest = read(private/"Writer_MANIFEST.json")["units"]
    roster = [m["unit"]["root_id"] for m in manifest if m["unit"]["method"]=="KEEP"]
    if not i:
        pilot_groups.update(cards[u]["group"] for u in roster)
    for u,r in zip(roster,read(private/"SETTLED.json")["rows"],strict=True):
        assert u not in fresh and r["positions"]==cards[u]["positions"]
        fresh[u]=r
        part = "pilot" if not i else ("remainder_seen_group" if cards[u]["group"] in pilot_groups else "remainder_additional_group")
        waves[part]["tasks"]+=1
        for j,t in enumerate(("detailed","figure14")):
            a,b = r["keep"][j],r["narrow"][j]
            if a is not None and b is not None:
                waves[part][t+"_positions"]+=r["positions"]
                waves[part][t+"_keep"]+=a
                waves[part][t+"_narrow"]+=b
out = defaultdict(Counter)
group_net = defaultdict(Counter)
comparison = Counter()
for u,c in sorted(cards.items()):
    if c["domain"]!="RPEval":
        continue
    f = families.setdefault(json.dumps(c["task"],sort_keys=True),len(families)+1)
    h = histories.setdefault(json.dumps([c["task"],c["sources"]],sort_keys=True),len(histories)+1)
    r=indexed[f,h]
    assert (r["stratum"],r["positions"])==(c["stratum"],c["positions"])
    changed=old[u]!=new[u]
    n=c["positions"]
    panel_arms = {a:r["scores"][a] for a in ("old","rp","memadapter")}
    panel_arms["repeat"] = fresh[u]["keep"] if changed else panel_arms["old"]
    panel_arms["candidate"] = fresh[u]["narrow"] if changed else panel_arms["old"]
    if all(None not in scores for scores in panel_arms.values()):
        comparison["tasks"] += 1
        comparison["positions"] += n
        for name,scores in panel_arms.items():
            for track,v in zip(("detailed","figure14"), scores, strict=True):
                comparison[track+"_"+name] += v
    for part in ("all",c["stratum"]):
        counts=out[part]
        counts["tasks"]+=1
        counts["changed"]+=changed
        for j,t in enumerate(("detailed","figure14")):
            base=r["scores"]["old"][j]
            a,b=(fresh[u]["keep"][j],fresh[u]["narrow"][j]) if changed else (base,base)
            if None in (base,a,b):
                counts[t+"_incomplete"]+=1
                continue
            counts[t+"_positions"]+=n
            for arm,v in (("base",base),("repeat",a),("candidate",b)):
                counts[t+"_"+arm]+=v
                counts[t+"_full_"+arm]+=v==n
            if part=="all":
                group_net[c["group"]][t+"_vs_repeat"]+=b-a
                group_net[c["group"]][t+"_vs_base"]+=b-base
sensitivity={}
for k in ("detailed_vs_repeat","detailed_vs_base","figure14_vs_repeat","figure14_vs_base"):
    values=[c[k] for c in group_net.values()]
    sensitivity[k]=[sum(values)-max(values),sum(values)-min(values)]
print(json.dumps(dict(waves=waves,panel=out,leave_one_group_out=sensitivity,matched_opponents=comparison),indent=2))
