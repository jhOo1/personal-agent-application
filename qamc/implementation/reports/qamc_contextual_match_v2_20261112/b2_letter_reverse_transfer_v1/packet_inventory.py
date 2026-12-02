"""Compare what QAMC and archived Strong Gate actually supplied on enrolled letters."""
from collections import Counter
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/"runs"/HERE.parent.name


def read(p):
    return json.loads(p.read_text())


pin=read(ROOT/HERE.name/"private/FROZEN.json")
base=read(ROOT/"b2_direct_packet_v1/private/SETTLED.json")["traces"]
archive=read(HERE.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
totals=Counter()
buckets=Counter()
partition={}
for r in archive:
    u=r["uid"]
    if r["method"]!="GEPA_SELECTED_BOUNDS" or u not in pin["cards"]:
        continue
    system,user=r["actor_request"]["messages"]
    task=json.loads(user["content"])
    pkt=base[u]["GENERAL_ONE"]["writer_packet"]
    assert all(task[k]==v for k,v in (("query",pkt["task"]["query"]),("current_context",pkt["task"]["current_context"]),
                                       ("fixed_facts",pkt["task"]["facts"])))
    gtext=system["content"].partition("<memories>")[2].partition("</memories>")[0].strip()
    assert not gtext or all(line.startswith("- ") for line in gtext.splitlines())
    g=[line[2:] for line in gtext.splitlines()]
    b=[s["text"] for s in pkt["history"]]
    assert len(set(b))==len(b) and len(set(g))==len(g)
    bucket=("ordered_equal" if b==g else "same_set_reordered" if set(b)==set(g) else
            "qamc_subset" if set(b)<set(g) else "gate_subset" if set(g)<set(b) else "different_sets")
    partition[u]=bucket
    buckets[bucket]+=1
    totals["letters"]+=1
    totals["qamc_sources"]+=len(b)
    totals["gate_sources"]+=len(g)
    totals["overlap"]+=len(set(b)&set(g))
    totals["qamc_only"]+=len(set(b)-set(g))
    totals["gate_only"]+=len(set(g)-set(b))
    totals["qamc_has_plan"]+=int(pkt["task_expert"] is not None)
assert totals["letters"]==31
if __name__ == "__main__":
    print(json.dumps({"same_task_context_facts":31,"comparison_by_letter":buckets,"counts":totals},indent=2,sort_keys=True))
