"""Compare the served rescue writer with both opponents on identical development tasks."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
import sys

here = Path(__file__).resolve().parent
prior = here.parent / "source_exclusion_rescue_v1"
sys.path.insert(0, str(prior))
with redirect_stdout(StringIO()):
    rescue = run_path(str(prior / "panel.py"))
    narrow = run_path(str(here.parent / "dominant_packet_contrast_v1/panel.py"))
bounds = run_path(str(here.parent / "b2_packet_state_policy_v1/position_bounds.py"))
bounds["verify_formula"]()
rows = []
groups = defaultdict(Counter)
totals = defaultdict(Counter)
all_scores = Counter()
for u, card in sorted(narrow["cards"].items()):
    if card["domain"] != "RPEval":
        continue
    assert rescue["cards"][u]["partition"] == "development"
    f = narrow["families"][json.dumps(card["task"], sort_keys=True)]
    h = narrow["histories"][json.dumps([card["task"], card["sources"]], sort_keys=True)]
    r = narrow["indexed"][f,h]
    scores = r["scores"]
    current = scores["old"]
    if narrow["old"][u] != narrow["new"][u]:
        current = narrow["fresh"][u]["narrow"]
    if u in rescue["choices"]:
        current = rescue["rows"][u]["restore"]
    assert all(type(v) is int for v in current)
    tracks = ("Detailed","Figure14")
    all_scores.update(dict(zip(tracks,current)))
    if any(None in scores[arm] for arm in ("rp","memadapter")):
        continue
    n = card["positions"]
    gold, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",rescue["cards"][u]["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    assert len(gold)==n and r["positions"]==n and r["stratum"]==card["stratum"]
    values = {"candidate":current,"rp":scores["rp"],"memadapter":scores["memadapter"]}
    rows.append((n,Counter(gold),values))
    for part in ("all",card["stratum"]):
        c = totals[part]
        c.update(tasks=1,positions=n)
        for arm, pair in values.items():
            for t,v in zip(tracks,pair):
                c[t+"_"+arm]+=v
                c[t+"_whole_"+arm]+=int(v==n)
    for arm in ("rp","memadapter"):
        for t,v,w in zip(tracks,current,values[arm]):
            groups[card["group"]][(arm,t)]+=v-w
assert list(all_scores.values()) == [717,714]
assert (len(rows),sum(r[0] for r in rows))==(150,818)
effects = {}
for arm in ("rp","memadapter"):
    effects[arm]={}
    for j,t in enumerate(tracks):
        data=[{"n":n,"labels":labels,"shared":False,t:[v["candidate"][j],v[arm][j]]} for n,labels,v in rows]
        changes=[c[(arm,t)] for c in groups.values()]
        effects[arm][t]=dict(group_wins=sum(v>0 for v in changes),group_losses=sum(v<0 for v in changes),
            group_ties=changes.count(0),drop_one_group_net=[sum(changes)-max(changes),sum(changes)-min(changes)],
            marginal_bounds={role:bounds["analyze"](data,t,role) for role in ("A","B","C","BC")})
print(json.dumps(dict(all_candidate=all_scores,matched=totals,external_differences=effects),indent=2))
