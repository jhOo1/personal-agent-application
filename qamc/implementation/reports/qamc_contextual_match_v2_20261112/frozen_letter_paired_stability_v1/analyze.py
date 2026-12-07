"""Paired, profile-sensitive evaluation of the frozen default, from archived grades."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
from pathlib import Path
from runpy import run_path
import json
import sys

base = Path(__file__).resolve().parent.parent
prior = base/"compiled_letter_brevity_delegation_v1"
sys.path.insert(0,str(prior))
with redirect_stdout(StringIO()):
    ctx = run_path(str(prior/"replay.py"))
panel = ctx["panel"]
category = panel["category"]

def endpoint(uid, draw, method, criterion):
    values = ctx["scores"][uid,draw,method]
    if values is None or criterion=="joint":
        return values and values["joint"]
    attributes = panel["attributes"][uid,draw,method]
    return int(values["completeness"]==5 and all(
        (v["label"]=="follow")==v["appropriate"] for v in attributes if category(v["preference"])=="other"))

def count_pair(counter, a, b):
    counter.update(n=1, frozen=a, opponent=b, wins=int(a>b), losses=int(a<b))

def analyze(opponent, criterion):
    paired, common = Counter(), Counter()
    draws = [Counter() for _ in range(3)]
    profiles = defaultdict(Counter)
    bounds = Counter()
    for uid in sorted(ctx["roster"]):
        assert ctx["cards"][uid]["partition"]=="development"
        gate_route = uid not in ctx["compiled"] or uid in ctx["changed"]
        method = "gate" if gate_route else "hybrid"
        possibilities = []
        for j in range(3):
            a,b = (endpoint(uid,j,m,criterion) for m in (method,opponent))
            vals=[(x,y) for x,y in product((0,1),(0,1))
                  if (a is None or x==a) and (b is None or y==b)
                  and (method!=opponent or x==y)]
            assert vals
            possibilities.append(vals)
            if a is None or b is None: continue
            count_pair(paired,a,b)
            if (uid,j) not in panel["matched"]: continue
            count_pair(common,a,b)
            count_pair(draws[j],a,b)
            count_pair(profiles[ctx["cases"][uid]["analysis_group_id"]],a,b)
        outcomes = [(sum(v[0] for v in pairs),sum(v[1] for v in pairs))
                    for pairs in product(*possibilities)]
        for key, threshold in (("draw",None),("majority",2),("all_three",3)):
            deltas=[a-b if threshold is None else int(a>=threshold)-int(b>=threshold) for a,b in outcomes]
            bounds[key+"_low"]+=min(deltas)
            bounds[key+"_high"]+=max(deltas)
    assert common["n"]==75 and len(profiles)==8
    net = common["frozen"]-common["opponent"]
    deltas = [p["frozen"]-p["opponent"] for p in profiles.values()]
    return dict(common=common,pairwise=paired,common_by_draw=draws,
                common_profile_deltas=sorted(deltas),
                common_leave_profile_out=[net-max(deltas),net-min(deltas)],
                assignment_bounds=bounds)
output={criterion:{opp:analyze(opp,criterion) for opp in ("gate","selectivity")}
        for criterion in ("joint","without_name_or_bold")}
print(json.dumps(output,indent=2))
