"""Check the overlay lock; optionally replay the restricted development receipts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess


here = Path(__file__).resolve().parent
reports = here.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--research", type=Path, help="Original research checkout for read-only replay")
args = parser.parse_args()
lock = json.loads((here / "RENDER_CANDIDATE.json").read_bytes())
for name, expected in lock["files"].items():
    if sha256((reports / name).read_bytes()).hexdigest() != expected:
        raise ValueError(f"Frozen file digest differs: {name}")

checks = {"hashes_verified": len(lock["files"])}
if args.research:
    research = str(args.research.resolve())
    command = ["bash", str(reports / "integrated_candidate_v1/run.sh"), research, "verify_render.py"]
    replay = json.loads(subprocess.check_output(command))
    if replay != lock["expected_replay"]:
        raise ValueError("Integrated renderer replay differs")
    cohort = reports / "benchpres_first_draw_reconciliation_v1"
    score = json.loads(subprocess.check_output(["bash", str(cohort / "run.sh"), research]))
    if score != json.loads((cohort / "SUMMARY.json").read_bytes()):
        raise ValueError("First-draw comparison differs")
    checks.update(replay=replay, assigned=score["results"]["all"]["assigned"],
                  jointly_scored=score["results"]["all"]["common"], new_inference=score["issued"])
print(json.dumps(checks, sort_keys=True))
