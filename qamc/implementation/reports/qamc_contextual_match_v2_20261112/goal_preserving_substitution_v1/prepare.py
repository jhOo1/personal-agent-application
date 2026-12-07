from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from runpy import run_path
import json
here=Path(__file__).resolve().parent
amend=run_path(str(here/"policy.py"))["amend"]
with redirect_stdout(StringIO()):
    replay=run_path(str(here.parent/"exposure_conditioned_expert_replay_v1/replay.py"))
e=replay["evidence"]
rows=replay["rows"]
cards=replay["cards"]
sha=e["p"]["sha"]
excluded={c["group"] for c in cards.values() if any(s in c["task"]["query"] for s in ("青岛看海","海南过春节"))}
seen=set()
jobs={}
all_eligible=0
for u in sorted(rows,key=lambda u:sha(["goal-preserving-substitution-1",u])):
    c=cards[u]
    if c["group"] in excluded: continue
    wire=e["writer_requests"][u]
    visible=[s["text"] for s,ok in zip(c["sources"],e["writer_state"][u][1],strict=True) if ok]
    new=amend(wire,visible)
    if new==wire: continue
    all_eligible+=1
    if c["group"] in seen or len(seen)==16:continue
    seen.add(c["group"])
    assert wire["model"]==new["model"]=="qwen3.8-flash"
    jobs[u]=dict(control=wire,substitute=new,archived=rows[u]["integrated"],n=c["positions"],stratum=c["stratum"],frames=c["score_frames"])
assert jobs
print(json.dumps(dict(jobs=jobs,eligible=all_eligible)))
