"""Bind the successful ignore-side response to the exactly scored Figure 17 fixed text."""
from contextlib import redirect_stdout
from io import StringIO
from runpy import run_path
import json
from replay import HERE, ROOT, read
from serve_specialist import uses_specialist
from shared_scope_full_panel import assigned_rows
from qamc.common import sha

with redirect_stdout(StringIO()):
    cold=run_path(str(HERE/'verify_cold.py'))
rows=assigned_rows()
private=ROOT/'qamc_p_gain_transfer_v1/private'
frozen=read(HERE/"GAIN_FIXED_CONTROLS.json")
links={}
for r in rows:
    links.setdefault((r["family"],r["inputs"]),[]).append(r)
jobs={}
for witness in frozen["pairs"]:
    ignore,=links[witness["task"],witness["ignore"]]
    uid=ignore["uid"]
    card=cold["cards"][uid]
    if ignore["cut"] and uses_specialist(card["task"]):
        # assigned_rows uses the verified fixed Figure 17 delivery for this case.
        jobs[uid]={"fixed_by_construction":True}
    elif uid in cold["deliveries"]:
        wire,answer=cold["deliveries"][uid]
        jobs[uid]={"verified_answer_sha":sha(answer)}
    else:
        jobs[uid]=None
print(json.dumps(jobs))
