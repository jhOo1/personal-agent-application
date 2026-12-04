"""Account for the new grade receipts and combine positive fixed-text witnesses."""
from collections import Counter
import json
from pathlib import Path

folder=Path(__file__).resolve().parent
run=folder.parents[2]/"runs"/folder.parent.name/"qamc_p_gain_transfer_v1"
def read(p):
    return json.loads(p.read_bytes())
trial=read(run/"private/SETTLED.json")
reverse=read(folder/"GAIN_REVERSE.json")["pairs"]
assert len(trial["rows"])==len(reverse)==15
states=Counter()
cost=0
unknown=0
for path in run.glob("*/visible/*/record.json"):
    record=read(path)
    wire=read(path.with_name("request.json"))
    assert wire["model"]=="qwen3.8-flash" and record["status"]!="PENDING_DELIVERY_UNKNOWN"
    if record["status"]=="OK":
        assert read(path.with_name("response.json"))["model"]==wire["model"]
    states[record["status"]]+=1
    usage=(record.get("usage") or {}).get("total_tokens")
    if usage is None:unknown+=1
    else: cost+=usage
assert sum(states.values())==trial["units"]["new_grade_units"]
rows=[]
for f,r in zip(trial["rows"],reverse,strict=True):
    assert all(f[k]==r[k] for k in ("group","task","ignore","applicable","FIGURE17_EMPTY","CLOSED_E"))
    left=r["ignore_side_reused_on_applicable"]
    right=f["transferred"]
    reverse_pair="at_least_one_pass" if "pass" in (left,right) else "both_fail" if left==right=="fail" else "unknown"
    any_text=any(x=="pass" for x in (left,right,f["FIGURE17_EMPTY"],f["CLOSED_E"]))
    rows.append(dict(**f,reverse=left,actual_pair_reuse=reverse_pair,any_known_shared_text=any_text))
counts={k:dict(Counter(r[k] for r in rows)) for k in ("reverse","transferred","actual_pair_reuse")}
print(json.dumps(dict(counts=counts, witnesses=sum(r["any_known_shared_text"] for r in rows), rows=rows,
                      grade_units=trial["units"],physical=states,reported_tokens=cost,unknown_usage=unknown),indent=2))
