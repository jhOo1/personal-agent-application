"""Count the author labels of exactly the restored development records."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import re
import sys

here=Path(__file__).resolve().parent
root=Path(sys.argv[1])/"runs"/here.parent.name
def read(path):
    return json.loads(path.read_bytes())

cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
units=read(root/here.name/"private/Writer_MANIFEST.json")["units"]
pairs=defaultdict(dict)
for entry in units:
    unit=entry["unit"]
    packet=json.loads(entry["request"]["messages"][1]["content"])
    pairs[unit["root_id"]][unit["method"]]={s["memory_id"]:s["text"] for s in packet["history"]}
counts=Counter()
for u,arms in pairs.items():
    c=cards[u]
    assert c["domain"]=="RPEval" and c["partition"]=="development"
    labels,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    truth={s["memory_id"]:(s["text"],l) for s,l in zip(c["sources"],labels,strict=True)}
    a,b=arms["NARROW"],arms["RESTORE"]
    assert a.keys()<b.keys() and all(b[k]==v for k,v in a.items())
    for k in b.keys()-a.keys():
        assert truth[k][0]==b[k]
        counts[truth[k][1]]+=1
print(json.dumps(dict(tasks=len(pairs),restored=counts),indent=2))
