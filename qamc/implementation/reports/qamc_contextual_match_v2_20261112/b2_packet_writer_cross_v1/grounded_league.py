"""Compare saved answers on common scored support and bound all-assigned gaps."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = json.loads((HERE.parent / "b2_same_task_delivery_v1/PAIRED_ROWS.json").read_bytes())
extra = json.loads((HERE / "GROUNDED_LEAGUE_ROWS.json").read_bytes())
for row, scores in zip(rows, extra, strict=True):
    row["scores"].update(scores)
methods = tuple(rows[0]["scores"])
assert len(rows) == 151
def panel(arms):
    common = [r for r in rows if all(None not in r["scores"][a] for a in arms)]
    pairs = [(i,p) for i in common if i["stratum"] == "all_A" for p in common
             if p["stratum"] != "all_A" and i["family"] == p["family"] and i["input_group"] != p["input_group"]]
    out = {}
    for arm in arms:
        def passes(r):
            return r["scores"][arm] == [r["positions"]]*2
        out[arm] = {"positions": [sum(r["scores"][arm][t] for r in common) for t in (0,1)],
                    "joint": {s: sum(passes(i) and passes(p) for i,p in pairs if p["stratum"] == s)
                              for s in ("B_only","contains_C")}}
    return {"tasks":len(common),"positions":sum(r["positions"] for r in common),
            "pairs":len(pairs),"by_stratum":{s:sum(p["stratum"] == s for _,p in pairs) for s in ("B_only","contains_C")},
            "scores":out}

result = {"full_lineup":panel(methods), "without_query_only":panel([a for a in methods if a!="query_only"]), "pairwise":{}}
for ref in methods:
    if ref == "grounded":
        continue
    record = panel(("grounded",ref))
    gaps = []
    for t in (0,1):
        lo = hi = 0
        for r in rows:
            x, y = r["scores"]["grounded"][t], r["scores"][ref][t]
            n = r["positions"]
            lo += (0 if x is None else x) - (n if y is None else y)
            hi += (n if x is None else x) - (0 if y is None else y)
        gaps.append([lo,hi])
    record["all_assigned_position_gap_bounds"] = gaps
    result["pairwise"][ref] = record
print(json.dumps(result,indent=2))
