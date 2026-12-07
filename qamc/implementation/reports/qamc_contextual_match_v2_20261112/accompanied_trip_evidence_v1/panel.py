from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path

from trip import generate

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    alignment = run_path(str(here.parent / "rescue_external_alignment_v1/panel.py"))
narrow = alignment["narrow"]
rescue = alignment["rescue"]
terminal = {}
cost = rescue["p"]["measure"](generate, terminal=terminal)
old = rescue["terminal"]
assert len(old) == len(terminal) == 216 and old.keys() == terminal.keys()
motives = {"implicit/038", "implicit/069", "implicit/130"}
reach = defaultdict(Counter)
rows = []
for uid, card in narrow["cards"].items():
    changed = terminal[uid] != old[uid]
    reach[card["domain"]].update(tasks=1, changed=int(changed))
    if not changed:
        continue
    assert card["domain"] == "RPEval" and rescue["cards"][uid]["partition"] == "development"
    assert terminal[uid] == narrow["old"][uid]
    assert terminal[uid][1] == narrow["run"]["trial"][uid,"KEEP"]
    key = (narrow["families"][json.dumps(card["task"],sort_keys=True)],
           narrow["histories"][json.dumps([card["task"],card["sources"]],sort_keys=True)])
    intact = narrow["indexed"][key]["scores"]["old"]
    concurrent = narrow["fresh"][uid]
    current = rescue["rows"][uid]["restore"] if uid in rescue["choices"] else concurrent["narrow"]
    assert all(type(x) is int for x in (*current,*intact))
    rows.append(dict(motivating=any(uid.endswith("/"+m) for m in motives),
                     group=card["group"],n=card["positions"],old=current,new=intact,
                     fresh_intact=concurrent["keep"],fresh_narrow=concurrent["narrow"],
                     comparable=old[uid][1] == narrow["run"]["trial"][uid,"NARROW"]))
out = {}
for name, cohort in (("all",rows),("other",[r for r in rows if not r["motivating"]])):
    def paired(a,b,selected):
        pairs = [r for r in selected if None not in (*r[a],*r[b])]
        return dict(paired=len(pairs),positions=sum(r["n"] for r in pairs),
                    sums=[[sum(r[k][j] for r in pairs) for j in (0,1)] for k in (a,b)])
    out[name] = dict(groups=len({r["group"] for r in cohort}),scheduled=paired("old","new",cohort),
                     same_wave=paired("fresh_narrow","fresh_intact",[r for r in cohort if r["comparable"]]))
before,after = out["all"]["scheduled"]["sums"]
print(json.dumps(dict(reach=reach,changes=out,full=[v+b-a for v,b,a in zip([717,714],after,before,strict=True)],
                      calls=cost["total_calls"]),indent=2))
