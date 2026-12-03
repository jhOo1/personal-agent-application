"""Dispatch only the first draws explicitly missing from the preflight wave."""
from collections import defaultdict
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_CROSS_DISPATCH"):
    shell = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    assert shell.read_text().count(marker) == 1 and __debug__
    os.environ["QAMC_CROSS_DISPATCH"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", shell.read_text().replace(marker,'script="$QAMC_CROSS_DISPATCH"'), str(shell),*sys.argv[1:]])

PARENT = HERE.parent / "b2_packet_state_policy_v1"
s = run_path(str(PARENT / "replay.py"))["s"]
from qamc.transport_helpers import atomic_json
wave = int(sys.argv[1])
assert 1 <= wave <= 14
root = s.ROOT / HERE.name
private = root / "private"
os.umask(0o077)
manifest = s.read(private / f"WAVE_{wave}.json")
rows = manifest["pending"]
assert rows and not (private / f"RETURN_{wave}.json").exists()
service = manifest["service"]
pin = s.read(s.BASE / "private/FROZEN.json")
assert pin["service"] == service == s.ext.PROBE.read_reference()[1] and s.sha(pin) == s.parent.ORIGINAL
groups = defaultdict(dict)
for uid,stage,h,wire in rows:
    assert uid in pin["cards"] and h == s.sha(wire) and wire["model"] == "qwen3.8-flash"
    label = f'Cross{wave}_{stage.replace("/", "_")}_{wire["max_tokens"]}'
    groups[label][uid,"STATIC_CROSS"] = wire
spec = {"service":service,"model":"qwen3.8-flash","cards":sorted(pin["cards"]),
        "wave_sha":s.sha(manifest),"limits":{stage:len(jobs) for stage,jobs in groups.items()}}
cls = run_path(str(s.parent.SOURCE))["Draws"]
paths = {}
with patch.dict(cls.__init__.__globals__,HERE=HERE,RUN=root,PRIVATE=private,PREP="no_new_preparation"):
    engine = cls(spec, True)
    for stage,jobs in groups.items():
        engine.stage(stage,jobs)
        for u,a,du,da,h in engine.origins[stage]:
            rec, = [r for r in engine.ledger if r["unit"]["stage"]==stage and r["unit"]["root_id"]==du and r["unit"]["method"]==da]
            path = root / stage / "visible" / engine.probe.sampling_key(rec["unit"]) / "record.json"
            assert s.receipt(str(path),jobs[u,a],service)["status"] == rec["status"]
            paths[u,h] = str(path.relative_to(s.REPO))
returns = [[u,stage,h,paths[u,h]] for u,stage,h,w in rows]
atomic_json(private / f"RETURN_{wave}.json",returns)
print("Recorded wave",wave,"assigned",len(rows),"physical",len(engine.ledger))
