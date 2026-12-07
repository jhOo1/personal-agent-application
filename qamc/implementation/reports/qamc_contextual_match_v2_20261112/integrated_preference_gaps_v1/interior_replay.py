"""Apply the frozen optional-aesthetics rule to the overlap of two executable paths."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from interior_policy import admit

with redirect_stdout(StringIO()):
    ctx = run_path(str(here/"exposure.py"))
root = ctx["p"]["ROOT"]
trial = root/"qamc_agreed_one_support_v1/private"
read = ctx["p"]["read"]
sha = ctx["p"]["sha"]
wires = {sha(row["request"]):row["request"] for row in read(trial/"Writer_MANIFEST.json")["units"]}
settled = read(trial/"SETTLED.json")
roster = ctx["schedule"]
focus, = (u for u in roster if u.endswith("170973f712068b817d5a"))
groups = set()
buckets = {s:Counter() for s in ("all", "outside_discovery_group")}
overlap = 0
for uid, arm, digest in read(trial/"FROZEN.json")["digests"]:
    if arm != "LOCAL" or uid not in ctx["empty_ids"]:
        continue
    overlap += 1
    card = roster[uid]
    prompt = wires[digest]["messages"][-1]["content"]
    source, = json.loads(prompt.split("<Personas>\n",1)[1].split("\n<Question>",1)[0])
    assert source in [s["text"] for s in card["sources"]]
    if not admit(card["task"]["query"],source):
        continue
    groups.add(card["group"])
    narrow = ctx["narrow"]
    family = narrow["families"][json.dumps(card["task"], sort_keys=True)]
    history = narrow["histories"][json.dumps([card["task"],card["sources"]], sort_keys=True)]
    current = ctx["practice_scores"].get(uid,narrow["indexed"][family,history]["scores"]["old"])
    for s,c in buckets.items():
        if s=="outside_discovery_group" and card["group"]==roster[focus]["group"]:
            continue
        c.update(tasks=1,positions=card["positions"])
        for j,t in enumerate(("DetailedJudge","Figure14Judge")):
            c[t+"_integrated"] += current[j]
            for a,g in settled["grades"][t][uid].items():
                assert g["status"]=="OK"
                c[t+"_"+a] += (g["match"] if j==0 else g)["matched"]
assert overlap <= len(settled["writers"])==47
print(json.dumps(dict(prior_triggers=47,still_empty=overlap,trigger_groups=len(groups),results=buckets),indent=2))
