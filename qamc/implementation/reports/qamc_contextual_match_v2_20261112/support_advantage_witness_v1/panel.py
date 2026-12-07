"""Attach prior scheduled grades only after actual deployment requests and paired draws are fixed."""
import json
import sys
import re
from collections import Counter,defaultdict
from pathlib import Path

here=Path(__file__).resolve().parent
root=Path(sys.argv[1])/"runs"/here.parent.name
def read(path):
    return json.loads(path.read_bytes())
private=root/here.name/"private"
data=read(private/"SETTLED.json")
jobs=read(private/"jobs.json")["jobs"]
cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
prior=read(here.parent/"source_exclusion_rescue_v1/RESULT.json")["tracks"]
source=read(here.parent/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
index={(r["task"],r["task_history"]):r for r in source}
families,histories={},{}
rows=dict(zip(jobs,data["rows"],strict=True))
counts=defaultdict(Counter)
for u,c in sorted(cards.items()):
    if c["domain"]!="RPEval":
        continue
    f=families.setdefault(json.dumps(c["task"],sort_keys=True),len(families)+1)
    h=histories.setdefault(json.dumps([c["task"],c["sources"]],sort_keys=True),len(histories)+1)
    if u not in rows:
        continue
    r=rows[u]
    a=index[f,h]
    assert (r["positions"],r["stratum"])==(a["positions"],a["stratum"])
    assert jobs[u]["PRIOR"]["messages"][0]["content"]=="You are a helpful assistant"
    wire=jobs[u]["OPTIONAL"]["messages"][1]["content"]
    labels,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    kept={l for src,l in zip(c["sources"],labels,strict=True) if json.dumps(src["text"],ensure_ascii=False) in wire}
    assert kept
    for subset in ("changed",r["stratum"],"selected_"+"".join(sorted(kept)),
                   "motivating" if r["motivating_query"] else "other_queries"):
        cnt=counts[subset]
        cnt["tasks"]+=1
        cnt["positions"]+=r["positions"]
        for j,t in enumerate(("detailed","figure14")):
            n=r["positions"]
            base=a["scores"]["old"][j]
            for arm in ("prior","optional"):
                val=r[arm][j]
                cnt[t+"_"+arm+"_delta_lo"]+=(val or 0)-base
                cnt[t+"_"+arm+"_delta_hi"]+=(n if val is None else val)-base
            x,y=r["prior"][j],r["optional"][j]
            if x is not None and y is not None:
                cnt[t+"_paired_positions"]+=n
                cnt[t+"_paired_prior"]+=x
                cnt[t+"_paired_optional"]+=y
            else:
                cnt[t+"_incomplete_pairs"]+=1
panel={t:{arm:[prior[t]["operational"][0]+counts["changed"][f"{t}_{arm}_delta_{bound}"] for bound in ("lo","hi")]
          for arm in ("prior","optional")} for t in prior}
print(json.dumps(dict(assigned=216,panel=panel,subsets=counts,physical={k:data[k] for k in ("groups","calls","tokens","statuses","old_cost","new_cost")}),indent=2))
