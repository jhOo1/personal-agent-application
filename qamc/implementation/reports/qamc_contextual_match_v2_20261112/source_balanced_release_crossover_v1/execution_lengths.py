"""Exploratory length check, using the already paired Chinese texts for both orders."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median
import sys
from qamc.common import parse_object

here=Path(__file__).resolve().parent
run=Path(sys.argv[1]).resolve()/"runs"/here.parent.name/"source_balanced_usable_default_v1"/"Delivery"/"visible"
paired=defaultdict(dict)
for receipt in run.glob("*/record.json"):
    r=json.loads(receipt.read_bytes())
    task=r["unit"]["root_id"]
    order=r["unit"]["method"]
    packet=json.loads(json.loads(receipt.with_name("request.json").read_bytes())["messages"][-1]["content"])
    l,rlen=len(packet["first"]),len(packet["second"])
    length=(l,rlen) if order=="forward" else (rlen,l)
    val=None
    if r["status"]=="OK":
        try:
            val=parse_object(json.loads(receipt.with_name("response.json").read_bytes())["answer"])["winner"]
        except (TypeError,ValueError,KeyError):
            pass
    names=("control","candidate") if order=="forward" else ("candidate","control")
    paired[task][order]=(length,{"first":names[0],"second":names[1],"tie":"tie"}.get(val))
counters=Counter()
pairs=[]
for views in paired.values():
    if set(views)!={"forward","reverse"}:
        continue
    lengths,a=views["forward"]
    other,b=views["reverse"]
    assert lengths==other
    pairs.append(lengths)
    if a==b and a in ("candidate","control"):
        diff=(lengths[1]-lengths[0])*(1 if a=="candidate" else -1)
        counters["longer" if diff>0 else "shorter" if diff<0 else "equal"]+=1
print(json.dumps(dict(pairs=len(pairs),control_median_characters=median(x for x,y in pairs),
                      candidate_median_characters=median(y for x,y in pairs),
                      candidate_longer=sum(y>x for x,y in pairs),winner_lengths=dict(counters)),indent=2))
