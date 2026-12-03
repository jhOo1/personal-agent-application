"""Index physical receipts of the frozen development candidate; contains no API client."""
import json
import os
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "b2_packet_state_policy_v1"
if not os.getenv("QAMC_FULL_CACHE_REPLAY"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    for name in ("QAMC_FULL_CACHE_REPLAY", "QAMC_GENERATOR_REPLAY", "QAMC_CONTROLS_REPLAY", "QAMC_GRADE_REPLAY"):
        os.environ[name] = "1"
    os.environ["QAMC_CACHE_SCRIPT"] = str(Path(__file__).resolve())
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    os.execvp("bash", ["bash", "-c", launcher.read_text().replace(marker, 'script="$QAMC_CACHE_SCRIPT"'), str(launcher)])
sys.path.insert(0, str(BASE))
with redirect_stdout(StringIO()) as capture:
    grading = run_path(str(BASE / "verify_grading.py"))
s = grading["s"]
assert json.loads(capture.getvalue()) == s.read(BASE / "GRADING_REPLAY.json")
generating = grading["run"]["frozen"]
cards = grading["cards"]
target = grading["candidate"]
index = {}
for uid, card in cards.items():
    ident = s.sha([card["task"],card["sources"]])
    assert uid not in index
    stages = {stage:str(path.relative_to(s.REPO)) for stage,path in generating["executed"][uid].items()}
    for (u,stage,field), vals in grading["uses"].items():
        if u == uid and target in vals:
            path = Path(vals[target][1])
            stages["grade/" + stage + "/" + field] = str((s.REPO/path).relative_to(s.REPO))
    index[uid] = {"input":ident, "uid":uid, "domain":card["domain"], "draws":{"1":stages}}

fr = s.ROOT / "b2_candidate_persist_fr3_v1/private"
counts = 0
for path in sorted((fr/"results").glob("*.json")):
    row = s.read(path)
    uid = row["uid"]
    card = cards[uid]
    ident = s.sha([card["task"],card["sources"]])
    stages = {}
    for stage,key in row["stages"].items():
        rec = fr / "transport/visible" / key / "record.json"
        stage = "grade/" + stage if stage.startswith("PersistNative/") else stage
        stages[stage] = str(rec.relative_to(s.REPO))
    assert str(row["draw"]) not in index[uid]["draws"]
    index[uid]["draws"][str(row["draw"])] = stages
    counts += 1
if counts != 48:
    raise RuntimeError("Complete the already registered 48 repeats before pinning full-panel reuse")
output = s.ROOT / HERE.name / "private/candidate_cache.json"
output.parent.mkdir(parents=True,exist_ok=True)
payload=json.dumps(index,sort_keys=True,ensure_ascii=False)
if output.exists():
    assert output.read_text() == payload
else:
    output.write_text(payload)
print(json.dumps({"development_inputs":len(index),"risk_repeats":counts,"index_sha256":s.sha(index)}))
