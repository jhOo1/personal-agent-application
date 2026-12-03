"""Development replay on already delivered RP and protected-specialist endpoints."""
from collections import Counter
import json
from runpy import run_path

from replay import HERE
from shared_scope_full_panel import assigned_rows, joint_bounds
from support_rp_route import use_rp


def main():
    rows = assigned_rows()
    rp = run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"]({r["uid"] for r in rows})
    counts = {}
    for mode in ("protected", "aligned", "presence"):
        triggered = Counter()
        for r in rows:
            ranks = rp[r["uid"]]["aggregation"]
            ipe,mle = ({x["memory_id"]:x[k] for x in ranks} for k in ("ipe_order","mle_order"))
            switch = mode != "protected" and use_rp(ipe,mle,aligned=mode=="aligned")
            if switch:
                triggered[r["stratum"]] += 1
            r[mode] = r["rp"] if switch else r["protected"]
        totals = []
        for i in range(2):
            known = [r for r in rows if r[mode][i] is not None]
            totals.append([sum(r[mode][i] for r in known),sum(r["positions"] for r in known)])
        pairs = {}
        for s in ("B_only","contains_C"):
            pool = [(a,b) for a in rows if a["stratum"]=="all_A" for b in rows
                    if b["stratum"]==s and a["family"]==b["family"] and a["inputs"]!=b["inputs"]]
            pairs[s] = [sum(joint_bounds(p,mode)[k] for p in pool) for k in (0,1)]
        counts[mode] = dict(triggers=triggered, scores=totals, pairs=pairs)
    print(json.dumps(counts,indent=2))


if __name__ == "__main__":
    main()
