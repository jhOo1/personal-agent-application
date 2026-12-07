"""Replay one precommitted policy against the same physical draws."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
from policy import writer_path

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    panel = run_path(str(here.parent / "compiled_letter_temperature_one_v1/panel.py"))
read, root, roster = (panel[k] for k in ("read", "root", "roster"))
scores, attrs, cases = (panel[k] for k in ("scores", "attributes", "cases"))
cards = read(root / "common_writer_composition_v1/private/FROZEN.json")["cards"]
compiled = {x["unit"]["root_id"]: x["request"] for x in read(
    root / "structured_letter_layout_v1/private/Writer_MANIFEST.json")["units"]
    if x["unit"]["method"] == "ORIGINAL"}
assert set(compiled) == panel["compiled"]
assert all(cards[u]["partition"] == "development" for u in roster)
changed = {u for u in compiled if writer_path(compiled[u], [s["text"] for s in cards[u]["sources"]]) == "gate"}
fields = ("aar", "aar_den", "mr", "mr_den", "completeness", "complete_den", "joint")
def evaluate(ids):
    totals = {a: Counter() for a in ("old", "new")}
    bounds = {k:[0,0] for k in ("aar","mr","completeness","joint")}
    deltas = defaultdict(Counter)
    draws = [Counter() for j in range(3)]
    repeat = Counter()
    for u in sorted(ids):
        profile = cases[u]["analysis_group_id"]
        target = read(panel["repo"] / cases[u]["evaluation_path"])["preference_label"]
        history = defaultdict(list)
        for j in range(3):
            a = scores[u,j,"hybrid"]
            path = "gate" if u in changed else "hybrid"
            b = scores[u,j,path]
            if u in changed:
                for k,maximum in (("aar",sum(target)),("mr",5-sum(target)),("completeness",5),("joint",1)):
                    low = int(k=="completeness")
                    bounds[k][0] += (b[k] if b else low) - (a[k] if a else maximum)
                    bounds[k][1] += (b[k] if b else maximum) - (a[k] if a else low)
            if a is None or b is None:
                continue
            assert (a["aar_den"],a["mr_den"]) == (b["aar_den"],b["mr_den"])
            for method,v in (("old",a),("new",b)):
                totals[method].update({k:v[k] for k in fields})
            draws[j].update(valid=1,old=a["joint"],new=b["joint"])
            deltas[profile].update(valid=1,joint=b["joint"]-a["joint"],aar=b["aar"]-a["aar"])
            if u in changed:
                pairs = []
                for arm in ("hybrid",path):
                    pairs.append({d["preference"]:d["label"]=="follow" for d in attrs[u,j,arm] if d["appropriate"]})
                assert pairs[0].keys()==pairs[1].keys()
                for pref in pairs[0]:
                    history[pref].append((pairs[0][pref],pairs[1][pref]))
        for pref,v in history.items():
            if len(v)!=3: continue
            o,n=(sum(x[i] for x in v) for i in range(2))
            repeat["positions_with_three_pairs"]+=1
            if o<=1:
                repeat["old_missed_at_least_twice"]+=1
                repeat["gate_followed_at_least_twice_on_these"]+=int(n>=2)
                repeat["brevity_among_old_repeat_misses"]+=int("short, simple" in pref.lower() or "concise" in pref.lower())
    return dict(assigned=len(ids),profiles=len({cases[u]["analysis_group_id"] for u in ids}),
                paired=totals,draws=draws,full_assignment_delta_bounds=bounds,
                profile_pair_deltas=sorted(deltas.values(),key=lambda v:(v["joint"],v["aar"],v["valid"])),
                repeat_position_pairs=repeat)

# Same draws for comparison with both original competitors; also retain deployment costs.
totals = defaultdict(Counter)
cold_tokens = Counter()
common = cold = 0
for u,j in panel["matched"]:
    paths = {"old":"hybrid","candidate":"gate" if u in changed else "hybrid",
             "gate":"gate","selectivity":"selectivity"}
    common += 1
    for name,path in paths.items():
        totals[name].update(scores[u,j,path])
    if all((u,j,path) in panel["costs"] for path in paths.values()):
        cold += 1
        for name,path in paths.items():
            cold_tokens[name] += panel["costs"][u,j,path]
print(json.dumps(dict(changed=evaluate(changed),full=evaluate(roster),common_comparison=totals,
                      common_draws=common,cost_draws=cold,cold_tokens=cold_tokens,
                      calls_per_deployment=44+len(changed)),indent=2))
