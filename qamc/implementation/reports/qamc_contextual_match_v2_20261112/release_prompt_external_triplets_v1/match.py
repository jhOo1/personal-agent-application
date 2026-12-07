"""Join the two pre-existing Match presentations on exactly the short-grader drafts."""
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from runpy import run_path
import json
import sys
here=Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    league=run_path(str(here.parent/"integrated_external_league_v1/league.py"))
    prep=run_path(str(here.parent/"goal_preserving_substitution_v1/prepare.py"))
cases=prep["jobs"]
root=league["root"]
rows=league["read"](root/"goal_preserving_substitution_v1/private/RESULT.json")["rows"]
pin=league["read"](root/here.name/"private/FROZEN.json")
assert set(cases)=={u for u,a,h in pin["jobs"] if a=="qamc"}
assert len(rows)==len(cases)==16
totals={a:[0,0] for a in ("qamc","rp","memadapter")}
paired={a:[[],[]] for a in ("rp","memadapter")}
for (u,c),r in zip(cases.items(),rows,strict=True):
    assert r["archived"]==c["archived"] and r["positions"]==c["n"]
    for a in totals:
        s=r["control"] if a=="qamc" else league["paired_rows"][u][a]
        for j,v in enumerate(s):
            assert type(v) is int
            totals[a][j]+=v
            if a in paired:
                paired[a][j].append(r["control"][j]-v)
contrast={a:[dict(wins=sum(v>0 for v in ds),ties=ds.count(0),losses=sum(v<0 for v in ds),
                  minimum_leave_one=sum(ds)-max(ds)) for ds in tracks] for a,tracks in paired.items()}
print(json.dumps(dict(tasks=len(rows),positions=sum(r["positions"] for r in rows),match=totals,contrast=contrast),indent=2))
