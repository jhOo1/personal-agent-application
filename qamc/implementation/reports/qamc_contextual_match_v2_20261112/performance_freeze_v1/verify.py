"""Compare four read-only development replays with their published evidence."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import json
import subprocess
import sys

here = Path(__file__).resolve().parent
base = here.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("research", type=Path)
args = parser.parse_args()
research = args.research.resolve()
lock = json.loads((here / "LOCK.json").read_bytes())
for name, digest in lock["files"].items():
    if name.startswith("research/"):
        path = research / name.removeprefix("research/")
    else:
        path = base / name
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Frozen asset changed: {name}")

def replay(spec):
    folder = base / spec["folder"]
    command = (["bash", str(folder/"run.sh")] if spec["entry"] == "run.sh"
               else [sys.executable, "-B", str(folder/spec["entry"])])
    result = subprocess.run([*command, str(research)], capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(f'{folder.name} failed ({result.returncode}): {result.stderr.decode()[-700:]}')
    observed = json.loads(result.stdout)
    expected = json.loads((folder/spec["expected"]).read_bytes())
    if observed != expected:
        raise ValueError(f"Replay differs: {folder.name}")
    return folder.name

with ThreadPoolExecutor(max_workers=2) as pool:
    verified = list(pool.map(replay, lock["replays"]))
print(json.dumps({"verified_replays":verified,"pinned_files":len(lock["files"])},indent=2))
