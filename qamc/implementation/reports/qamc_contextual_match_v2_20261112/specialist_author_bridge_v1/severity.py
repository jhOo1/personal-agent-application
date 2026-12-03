"""Read Figure 14 severity on exactly the deliveries used for the 35-source table."""
from pathlib import Path
import json
import compare as t

here=Path(__file__).resolve().parent
original=t.READ(t.ROOT/here.name/"private/FROZEN.json")
run=t.ROOT/"specialist_qwen35_completion_v1"
pin=t.READ(run/"private/FROZEN.json")
assert pin["parent"]==t.sha(original)
refs=dict(pin["archived"])
for uid,arm,h in pin["fresh"]:
    refs[h]={"path":str(t.stage_file(run,"Figure14Judge",uid,arm,h).relative_to(t.REPO))}
cards=t.READ(t.ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
ids={u for u,c in cards.items() if c["domain"]=="RPEval"}
rows={}
for u,a,raw in original["rows"]:
    wire={**original["requests"][raw],"model":"qwen3.8-flash"}
    status,answer=t.receipt(t.REPO/refs[t.sha(wire)]["path"],wire,pin["service"],ids)
    grade=t.rpe_score({"status":status,"answer":answer},cards[u],"Figure14Judge")
    assert grade["status"]=="OK"
    rows[u,a]=grade
baseline=t.READ(here/"QWEN35.json")["result"]
arms=tuple(baseline["scores"])
output={}
for stratum in ("all","all_A","B_only","contains_C"):
    roots=[u for u in original["positions"] if stratum=="all" or cards[u]["stratum"]==stratum]
    target=baseline if stratum=="all" else baseline["strata"][stratum]
    assert all(sum(rows[u,a]["matched"] for u in roots)==target["scores"][a]["match"] for a in arms)
    output[stratum]={}
    for metric in ("FB","UPB","RII","LF","VG","Judge"):
        us=[u for u in roots if all(metric in rows[u,a]["severity"] for a in arms)]
        values={a:sum(rows[u,a]["severity"][metric] for u in us) for a in arms}
        diffs=[rows[u,"specialist"]["severity"][metric]-rows[u,"empty"]["severity"][metric] for u in us]
        output[stratum][metric]={"tasks":len(us),"totals":values,"specialist_lower_equal_higher_vs_empty":
                                 [sum(d<0 for d in diffs),diffs.count(0),sum(d>0 for d in diffs)]}
print(json.dumps(output,indent=2))
