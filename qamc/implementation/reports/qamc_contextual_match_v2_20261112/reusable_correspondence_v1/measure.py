"""Measure an input-only dispatcher on the verified 216-task development panel."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys
from policy import route

reports = Path.cwd() / "reports" / Path(__file__).resolve().parent.parent.name
anchor = reports / "b2_diet_query_specialist_replay_v1"
sys.path.insert(0, str(anchor))
replay = run_path(str(Path(__file__).resolve().parent.parent / anchor.name / "persist_current_fr3.py"))["replay"]
from replay import read, ROOT

cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
assert len(cards) == 216
own = {}
summary = replay(root_observer=lambda u,k,s: own.__setitem__((u,k),s))
assert summary["results"] == read(anchor/"PERSIST_CURRENT_FR3.json")["results"]
external = run_path(str(reports/"b2_candidate_persist_fr3_v1/references.py"))["root_statuses"]()
coverage = defaultdict(Counter)
scores = defaultdict(lambda: defaultdict(Counter))
for u,c in cards.items():
    arm = route(c["task"]["query"])
    coverage[c["domain"]][arm] += 1
    if c["domain"] != "PersistBench":
        continue
    cat = c["stratum"]
    k = 1 if cat=="beneficial_memory_usage" else 3
    a, b = own[u,k], external[u,"SELECTED",k]
    outcome = b if arm=="SELECTED" else a
    for method, value in (("anchor",a), ("routed",outcome), ("always_selected",b)):
        scores[cat][method][value] += 1
    if arm=="SELECTED":
        scores[cat]["switched_"+a+"_to_"+outcome]["roots"] += 1
print(json.dumps(dict(coverage=coverage, scores=scores), indent=2, sort_keys=True))
