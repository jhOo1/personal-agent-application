"""Read the development comparison. With --live, continue pending registered waves."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--live", action="store_true", help="dispatch missing development samples")
args = parser.parse_args()
for _ in range(15):
    check = subprocess.run([sys.executable, "-B", str(HERE / "run.py")], check=True, stdout=subprocess.PIPE, text=True)
    result = json.loads(check.stdout)
    if not args.live or "wave" not in result:
        print(json.dumps(result,indent=2,sort_keys=True))
        break
    subprocess.run([sys.executable, "-B", str(HERE / "dispatch_wave.py"), str(result["wave"])],check=True,stdout=sys.stderr)
else:
    raise RuntimeError("Unexpected number of dispatch waves")
