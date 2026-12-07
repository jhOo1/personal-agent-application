"""Read only the assigned development grades and pair each valid severity field."""
from collections import Counter,defaultdict
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(sys.argv[1])/"runs"/here.parent.name
def read(path):
    return json.loads(path.read_bytes())

out = {}
for name in (here.name,):
    cells={}
    for stage, fields in (("DetailedJudge",("OPB","UPB","RII","FM","VG")),("Figure14Judge",("FB","UPB","RII","LF","VG"))):
        pairs=defaultdict(dict)
        for p in (root/name/stage/"visible").glob("*/record.json"):
            rec=read(p)
            if rec["status"] != "OK":
                unit=rec["unit"]
                pairs[unit["root_id"]][unit["method"]]={}
                continue
            assert rec["returned_models"]==["qwen3.8-flash"]
            u=rec["unit"]
            raw=read(p.with_name("response.json"))["answer"].strip()
            if raw.startswith("```"):
                raw=raw.split("\n",1)[1].rsplit("```",1)[0]
            pairs[u["root_id"]][u["method"]]=json.loads(raw)
        assert len(pairs)==14
        measures=defaultdict(Counter)
        for pair in pairs.values():
            for key in fields:
                a,b=(pair[k].get(key) for k in ("NARROW","RESTORE"))
                if any(str(x) not in "0 1 2 3 4 5".split() for x in (a,b)):
                    measures[key]["invalid_pairs"]+=1
                    continue
                measures[key]["pairs"]+=1
                measures[key]["narrow"]+=int(a)
                measures[key]["restore"]+=int(b)
        cells[stage]=measures
    out[name]=cells
print(json.dumps(out,indent=2))
