"""Generate fixed writer alternatives on compact packets from unused development groups."""
from copy import deepcopy
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
if sys.argv[1:] != ["prepare"]:
    jobs = json.loads(subprocess.check_output([sys.executable, __file__, "prepare"]))
    backend = run_path(str(HERE.parent/"feasible_fallback_writer_v1/trial.py"))
    backend["run"](HERE.name, jobs)
    raise SystemExit
sys.path.insert(0,str(HERE.parent/"b2_diet_query_specialist_replay_v1"))
source = run_path(str(HERE.parent/"writer_by_visible_role_v1/distinct_sources.py"))
packets = {}
counts = source["inventory"](packets)
assert len(packets) == 3
root, read = source["ROOT"], source["read"]
templates = {}
for study in ("feasible_fallback_writer_v1", "self_contained_option_writer_v1"):
    for path in (root/study/"Writer/visible").glob("*/record.json"):
        method = read(path)["unit"]["method"]
        template = read(path.with_name("request.json"))["messages"][0]["content"]
        suffix = template.rsplit("\n\n",1)[1]
        assert templates.setdefault(method,suffix) == suffix
assert set(templates) == {"GENERAL","FEASIBLE","CONSTRUCT"}
jobs = {}
for uid, wire in packets.items():
    jobs[uid] = {}
    for method,suffix in templates.items():
        w = deepcopy(wire)
        w["messages"][0]["content"] += "\n\n" + suffix
        jobs[uid][method] = w
archive = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
assert all(uid in archive["cards"] for uid in jobs)
print(json.dumps(jobs))
