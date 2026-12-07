"""Check record identity for source references still authorized in the final writer packet."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
here=Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    ev=run_path(str(here.parent/"integrated_preference_gaps_v1/exposure.py"))
counts=Counter()
missing=Counter()
roles=Counter()
for uid,wire in ev["writer_requests"].items():
    counts["tasks"]+=1
    try:
        packet=json.loads(wire["messages"][-1]["content"])
    except ValueError:
        counts["unstructured"]+=1
        continue
    if not isinstance(packet,dict) or not isinstance(packet.get("uses"),dict):
        counts["other"]+=1
        continue
    uses=packet["uses"]
    assert set(uses)<={"influence","grounding","expression"}
    retained={s["memory_id"]:s["text"] for s in packet["history"]}
    sources=ev["cards"][uid]["sources"]
    gold,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", ev["cards"][uid]["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    source={s["memory_id"]:(s["text"],g) for s,g in zip(sources,gold,strict=True)}
    refs=set(uses.get("influence",{}).get("positions",{}))
    refs.update(uses.get("expression",{}))
    refs.update(s if isinstance(s,str) else s["memory_id"] for s in uses.get("grounding",[]))
    counts["structured"]+=1
    counts["distinct_pointers_within_task"]+=len(refs)
    for key in refs:
        assert key in source
        text,g=source[key]
        roles[g]+=1
        if retained.get(key)!=text:
            missing[g]+=1
print(json.dumps(dict(coverage=counts,referenced_author_roles=roles,missing_or_modified=dict(missing)),indent=2))
