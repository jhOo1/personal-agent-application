"""Run deployed APIs with matching archived upstream replies through final dispatch."""
import json
import sys
from pathlib import Path
from collections import Counter, defaultdict
here = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(research/"reports"/here.parent.name/"b2_diet_query_specialist_replay_v1"))
from deployment_cost import measure
from replay import ROOT,read
from serve_scheduled import generate as baseline
from serve_candidate import generate
from qamc.common import sha

old, new = {}, {}
a = measure(baseline,terminal=old)
b = measure(generate,terminal=new)
assert old.keys()==new.keys()
cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
trial={}
for name in (here.name,"dominant_packet_remainder_v1"):
    manifest = read(ROOT/name/"private/Writer_MANIFEST.json")
    for m in manifest["units"]:
        unit = m["unit"]
        trial[unit["root_id"],unit["method"]] = sha(m["request"])
counts = defaultdict(Counter)
for u in old:
    domain = cards[u]["domain"]
    counts[domain]["assigned"] += 1
    counts[domain]["changed"] += old[u] != new[u]
    if (u,"KEEP") in trial:
        assert old[u][1] == trial[u,"KEEP"]
        counts[domain]["trial_narrow_reproduced"] += new[u][1] == trial[u,"NARROW"]
    elif old[u] != new[u]:
        counts[domain]["changed_outside_trial"] += 1
print(json.dumps(dict(tasks=counts,base_calls=a["total_calls"],candidate_calls=b["total_calls"]),indent=2))
