"""Cross-fit a finite expert router on observable writer-input states."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
import sys

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    evidence = run_path(str(here.parent / "integrated_preference_gaps_v1/exposure.py"))
    league = run_path(str(here.parent / "integrated_external_league_v1/league.py"))
rows = league["paired_rows"]
cards = league["cards"]
experts = ("integrated", "ipec_fig17", "rp", "memgate_fig17", "memadapter")
states = {}
groups = {}
strata = {}
visibility = {}
for uid in rows:
    empty, flags = evidence["writer_state"][uid]
    states[uid] = "empty" if empty else ("sparse" if 2*sum(flags)<len(flags) else "dense")
    groups[uid] = cards[uid]["group"]
    frame = cards[uid]["score_frames"]["DetailedJudge"]["messages"][1]["content"]
    labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
    relevant = [flag for role, flag in zip(labels, flags, strict=True) if role in "BC"]
    visibility[uid] = ("all_verbatim" if all(relevant) else "some_verbatim" if any(relevant) else "none_verbatim") if relevant else "no_BC"
    strata[uid] = "contains_C" if "C" in labels else ("B_no_C" if "B" in labels else "all_A")
assert len(rows)==150 and set(states.values())=={"empty","sparse","dense"}
def delta(uid, expert):
    return tuple(b-a for a,b in zip(rows[uid]["integrated"],rows[uid][expert],strict=True))
def choose(ids):
    best = (0,0)
    choice = experts[0]
    for expert in experts[1:]:
        gains = [sum(delta(u,expert)[j] for u in ids) for j in range(2)]
        key = min(gains),sum(gains)
        if key[0]>0 and key>best:
            best,choice = key,expert
    return choice
totals = defaultdict(Counter)
decisions = Counter()
opportunities = defaultdict(Counter)
for u in rows:
    choice = choose([v for v in rows if groups[v]!=groups[u] and states[v]==states[u]])
    decisions[states[u]+"/"+choice]+=1
    for bucket in ("all",strata[u],states[u]):
        c = totals[bucket]
        c.update(tasks=1,positions=cards[u]["positions"],switched=int(choice!=experts[0]))
        for j,t in enumerate(("detailed","figure14")):
            c[t+"_chosen"]+=rows[u][choice][j]
            c[t+"_incumbent"]+=rows[u]["integrated"][j]
    if strata[u]!="all_A":
        c=opportunities[visibility[u]]
        winners=[e for e in experts[1:] if min(delta(u,e))>0]
        c.update(tasks=1,has_two_track_winner=int(bool(winners)))
        c.update(winners)
        if winners and "--inspect" in sys.argv:
            print(visibility[u], cards[u]["task"]["query"].splitlines()[0],
                  rows[u]["integrated"], {e:rows[u][e] for e in winners},file=sys.stderr)
print(json.dumps(dict(groups=len(set(groups.values())),totals=totals,heldout_choices=decisions,
                      mixed_task_strict_opportunities=opportunities),indent=2))
