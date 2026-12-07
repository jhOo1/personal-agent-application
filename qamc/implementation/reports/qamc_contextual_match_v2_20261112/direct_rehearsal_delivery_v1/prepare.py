"""Derive paired writer requests from the deployed language-branch requests."""
import json
import sys
from pathlib import Path
from practice import adapt
from qamc.common import sha
here = Path(__file__).resolve().parent
root = Path(sys.argv[1]) / "runs" / here.parent.name
old = json.loads((root/"empty_writer_residuals_v1/private/practice_jobs.json").read_bytes())
pool = {h:w for h,m,w in old["jobs"] if m == "PRACTICE"}
jobs, links = {}, []
for uid, method, digest in old["links"]:
    if method != "PRACTICE":
        continue
    control = pool[digest]
    assert sha(control) == digest
    for arm,wire in (("PRIOR",control),("PRACTICE",adapt(old["queries"][uid],control))):
        key = sha(wire)
        jobs[key,arm] = wire
        links.append([uid,arm,key])
assert len(old["queries"])==13 and len(jobs)==16
data = dict(jobs=[[h,m,w] for (h,m),w in jobs.items()],links=links,queries=old["queries"],positions=old["positions"])
dest = root/here.name/"private/practice_jobs.json"
dest.parent.mkdir(parents=True,exist_ok=True)
if dest.exists():
    assert json.loads(dest.read_bytes()) == data
else:
    dest.write_text(json.dumps(data,ensure_ascii=False))
