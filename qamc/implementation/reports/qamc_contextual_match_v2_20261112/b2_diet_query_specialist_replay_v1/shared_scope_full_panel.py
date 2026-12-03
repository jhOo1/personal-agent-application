"""Evaluate the frozen source-protected route on the full development assignment."""
import json

from replay import HERE, ROOT, load_panel, read
from shared_scope_replay import withdraw


def score_bounds(value, size):
    return (0, size) if value is None else (value, value)


def joint_bounds(members, arm):
    unknown = False
    for row in members:
        for value in row[arm]:
            if value is None:
                unknown = True
            elif value != row["positions"]:
                return (0, 0)
    return (0, 1) if unknown else (1, 1)


def assigned_rows():
    cards, grades, *_ = load_panel()
    paired = read(HERE.parent / "b2_same_task_delivery_v1/PAIRED_ROWS.json")
    extra = read(HERE.parent / "b2_packet_writer_cross_v1/GROUNDED_LEAGUE_ROWS.json")
    updates = {}
    tracks = ("DetailedJudge","Figure14Judge")
    for name in ("cold_specialist_completion_v1", "cold_specialist_bypass_v1"):
        batch = read(ROOT/name/"private/SETTLED.json")
        for u in batch["writers"]:
            assert u not in updates
            g, h = (batch["scores"][t].get(u,{}) for t in tracks)
            updates[u] = [(g.get("match") or {}).get("matched") if g.get("status")=="OK" else None,
                          h.get("matched") if h.get("status")=="OK" else None]
    assert set(updates) <= grades.keys()
    rows = []
    for u,r,e in zip(sorted(grades),paired,extra,strict=True):
        c=cards[u]
        fixed=updates.get(u, grades[u]["specialist"])
        q=c["task"]
        cut=not q["facts"] and not q["current_context"] and withdraw(q["query"], [s["text"] for s in c["sources"]], True)
        rows.append(dict(uid=u,grounded=e["grounded"],positions=r["positions"],fixed=fixed,
                         protected=e["query_only"] if cut else fixed, empty=e["query_only"],
                         rp=r["scores"]["RPR_PAPER_FULL"], memadapter=r["scores"]["RELEASED_MEMADAPTER"],cut=cut,stratum=r["stratum"],
                         family=r["family"],inputs=r["input_group"],
                         legacy=all(None not in x for x in [*r["scores"].values(),*e.values()])))
    assert len(rows)==151 and sum(r["legacy"] for r in rows)==145
    return rows


def main():
    rows = assigned_rows()
    out={}
    for label,subset in [("all",rows),("outside_common",[r for r in rows if not r["legacy"]]),
                         ("previous_common",[r for r in rows if r["legacy"]])]:
        entry={"assigned":len(subset),"positions":sum(r["positions"] for r in subset),"overrides":sum(r["cut"] for r in subset)}
        for arm in ("fixed","protected","empty","rp","memadapter"):
            entry[arm]=[]
            for i in range(2):
                known=[r for r in subset if r[arm][i] is not None]
                entry[arm].append({"scored_tasks":len(known),"scored_positions":sum(r["positions"] for r in known),
                                   "observed":sum(r[arm][i] for r in known),
                                   "bounds":[sum(score_bounds(r[arm][i],r["positions"])[k] for r in subset) for k in (0,1)]})
        entry["paired_gain_bounds"]=[]
        for i in range(2):
            bounds=[0,0]
            for r in subset:
                if r["cut"]:
                    a,b=score_bounds(r["protected"][i],r["positions"]),score_bounds(r["fixed"][i],r["positions"])
                    bounds[0]+=a[0]-b[1]
                    bounds[1]+=a[1]-b[0]
            entry["paired_gain_bounds"].append(bounds)
        entry["joint_by_stratum"]={}
        for s in ("B_only","contains_C"):
            pairs=[(a,b) for a in subset if a["stratum"]=="all_A" for b in subset
                   if b["stratum"]==s and a["family"]==b["family"] and a["inputs"]!=b["inputs"]]
            entry["joint_by_stratum"][s]={"pairs":len(pairs),**{arm:[sum(joint_bounds(pair,arm)[k] for pair in pairs)
                for k in (0,1)] for arm in ("fixed","protected","empty","rp","memadapter")}}
        out[label]=entry
    assert [x["observed"] for x in out["previous_common"]["protected"]]==[687,681]
    print(json.dumps(out,indent=2))


if __name__=="__main__":
    main()
