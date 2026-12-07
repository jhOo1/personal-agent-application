from pathlib import Path
from runpy import run_path
from contextlib import redirect_stdout
from io import StringIO
import json,sys

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()/"runs"/here.parent.name
settled=root/"optional_source_exchange_v1/private/RESULT.json"
assert settled.is_file(), "Requires the existing complete exchange run"
with redirect_stdout(StringIO()):
    ctx=run_path(str(here.parent/"optional_source_exchange_v1/trial.py"))
cards=ctx["cards"]
donors={}
for (_,uid),row in zip(ctx["pairs"],ctx["read"](settled)["rows"],strict=True):
    r=row["from_support"]
    if all(v==r[k+"_n"] for k in ("home","away") for v in r[k]):
        donors[uid]=ctx["answers"][uid,"LOCAL"]
if __name__=="__main__" and len(sys.argv)>2 and sys.argv[2]=="donors":
    print(json.dumps(list(donors)))
elif __name__=="__main__":
    print(json.dumps(dict(assignments=len(donors),tasks=len({ctx["sha"](cards[u]["task"]) for u in donors}),
                          groups=len({cards[u]["group"] for u in donors}),
                          answers=len(set(donors.values()))),indent=2))
