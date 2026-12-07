"""Compare the strong query-only endpoint with RP on the exposed supporting stratum."""
from pathlib import Path
import json

base = Path(__file__).resolve().parent.parent
data = json.loads((base/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json").read_bytes())
rows = [r for r in data["rows"] if r["stratum"]=="B_only"]
def dominates(a,b):
    return min(x-y for x,y in zip(a,b))>=0 and a!=b
def totals(arm):
    return [sum(r["scores"][arm][j] for r in rows) for j in range(2)]
assert len(rows)==24
wins = [r for r in rows if dominates(r["scores"]["rp"],r["scores"]["old"])]
print(json.dumps(dict(tasks=len(rows),positions=sum(r["positions"] for r in rows),
    totals={m:totals(m) for m in ("old","rp","empty")},
    rp_dominates=len(wins),empty_matches_or_beats_rp=sum(all(a>=b for a,b in zip(r["scores"]["empty"],r["scores"]["rp"])) for r in wins),
    empty_dominates_anchor=sum(dominates(r["scores"]["empty"],r["scores"]["old"]) for r in rows),
    anchor_dominates_empty=sum(dominates(r["scores"]["old"],r["scores"]["empty"]) for r in rows),
    identical_scores=sum(r["scores"]["empty"]==r["scores"]["old"] for r in rows)),indent=2))
