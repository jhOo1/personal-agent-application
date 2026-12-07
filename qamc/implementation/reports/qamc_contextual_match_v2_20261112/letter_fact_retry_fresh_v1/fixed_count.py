"""Exact acceptance-count control on resolved archived triggered pairs."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations
from pathlib import Path
from runpy import run_path
import json

here = Path(__file__).resolve().parent
guard = run_path(str(here.parent/"letter_fact_retention_v1/policy.py"))["preserves"]
out = {}
for label in ("style","guard"):
    pairs = []
    def observe(first, other, take, delivered):
        pairs.append((first,other,take,delivered))
    hooks = {"observe_pair": observe}
    if label == "guard":
        hooks["accept_retry"] = guard
    with redirect_stdout(StringIO()):
        run_path(str(here.parent/"letter_style_retry_v1/replay.py"),init_globals=hooks)
    comparable = [(b["joint"]-a["joint"],int(t)) for a,b,t,d in pairs if a and b and d]
    k = sum(t for _,t in comparable)
    hist = Counter(sum(combo) for combo in combinations([v for v,_ in comparable],k))
    observed = sum(v*t for v,t in comparable)
    out[label] = dict(triggered=len(pairs),delivered_and_both_scored=len(comparable),
                      accepted=k,observed=observed,distribution=hist,
                      equal_or_better=sum(n for v,n in hist.items() if v>=observed),
                      allocations=sum(hist.values()))
print(json.dumps(out,indent=2))
