#!/usr/bin/env bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
# Use the companion's original environment, substituting only the Python entry point.
export QAMC_PLAN_TRIAL_FILE="$dir/trial_plan.py"
launcher="$dir/../b2_letter_direct_action_v1/trial.sh"
python3 -B - "$launcher" "$@" <<'PY'
import os, sys
from pathlib import Path
path = Path(sys.argv[1]).resolve()
original = path.read_text()
marker = 'script="$1/direct_letter.py"'
if original.count(marker) != 1:
    raise SystemExit("Companion launcher changed")
os.execvp("bash", ["bash", "-c", original.replace(marker, 'script="$QAMC_PLAN_TRIAL_FILE"'), str(path), *sys.argv[2:]])
PY
