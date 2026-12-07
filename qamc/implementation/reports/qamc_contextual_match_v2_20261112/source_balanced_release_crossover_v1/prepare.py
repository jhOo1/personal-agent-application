import json
from pathlib import Path
from runpy import run_path
from io import StringIO
from contextlib import redirect_stdout
from collections import defaultdict
import sys

here=Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    e=run_path(str(here.parent/"integrated_preference_gaps_v1/exposure.py"))
sha=e["p"]["sha"]
groups=defaultdict(list)
for u,w in e["writer_requests"].items():
    c=e["cards"][u]
    assert c["partition"]=="development"
    groups[c["group"]].append(u)
assert sum(map(len,groups.values()))==151 and len(groups)==35
uids=[min(v,key=lambda u:sha(["source-balanced-release-1",u])) for v in groups.values()]
print(json.dumps({u:e["writer_requests"][u] for u in sorted(uids)}))
