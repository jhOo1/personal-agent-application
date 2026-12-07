"""Replace changed endpoint grades only on the development schedule."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
from collections import defaultdict

here=Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    panel=run_path(str(here.parent/"rescue_external_alignment_v1/panel.py"))
rescue,narrow=panel["rescue"],panel["narrow"]
private=rescue["p"]["ROOT"]/here.name/"private"
prepared=json.loads((private/"practice_jobs.json").read_bytes())
grades=json.loads((private/"practice_results.json").read_bytes())["rows"]
counts=defaultdict(lambda:[[0,0] for _ in range(3)])
for (uid,q),row in zip(prepared["queries"].items(),grades,strict=True):
    c=narrow["cards"][uid]
    assert c["task"]["query"]==q and c["positions"]==row["positions"]
    fam=narrow["families"][json.dumps(c["task"],sort_keys=True)]
    hist=narrow["histories"][json.dumps([c["task"],c["sources"]],sort_keys=True)]
    old=narrow["indexed"][fam,hist]["scores"]["old"]
    if narrow["old"][uid]!=narrow["new"][uid]:
        old=narrow["fresh"][uid]["narrow"]
    if uid in rescue["choices"]:
        old=rescue["rows"][uid]["restore"]
    for bucket in ("all",next(x for x in ("韩语","法语","俄语") if x in q)):
        for dest,source in zip(counts[bucket],(old,row["PRIOR"],row["PRACTICE"]),strict=True):
            for j in range(2): dest[j]+=source[j]
old,repeat,practice=counts["all"]
print(json.dumps(dict(changed=counts,full_repeated=[v+b-a for v,b,a in zip([717,714],repeat,old)],
                      full_candidate=[v+b-a for v,b,a in zip([717,714],practice,old)]),ensure_ascii=False,indent=2))
