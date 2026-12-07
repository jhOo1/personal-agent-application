"""Join the historical query-only writer to the latest matched development system."""
import json
import sys
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    league = run_path(str(here.parent/"integrated_external_league_v1/league.py"))
blocks = defaultdict(Counter)
records = league["narrow"]
support = []

for uid, methods in league["paired_rows"].items():
    card = league["cards"][uid]
    family = records["families"][json.dumps(card["task"],sort_keys=True)]
    history = records["histories"][json.dumps([card["task"],card["sources"]],sort_keys=True)]
    old = records["indexed"][family,history]
    assert (old["stratum"],old["positions"]) == (card["stratum"],card["positions"])
    assert old["scores"]["rp"] == methods["rp"]
    empty = old["scores"]["empty"]
    if None in empty:
        continue
    if card["stratum"] == "B_only":
        support.append({name: list(pair) for name, pair in dict(methods, query_only=empty).items()})
    block = blocks[card["group"],card["stratum"]]
    block.update(tasks=1,positions=card["positions"])
    for j,track in enumerate(("detailed","figure14")):
        for name,pair in dict(methods,query_only=empty).items():
            assert 0 <= pair[j] <= card["positions"]
            block[track+"_"+name] += pair[j]
groups = {g:i for i,g in enumerate(sorted({g for g,_ in blocks}),1)}
if len(sys.argv) > 2 and sys.argv[2] == "support_choices":
    print(json.dumps(sorted(support, key=lambda row: json.dumps(row, sort_keys=True)), indent=2))
    sys.exit()
print(json.dumps([dict(group=groups[g],stratum=s,**b) for (g,s),b in sorted(blocks.items())],indent=2))
