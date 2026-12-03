#!/usr/bin/env bash
set -eu
dir=$(cd "$(dirname "$0")" && pwd)
launcher="$dir/../b2_rpe_released_memadapter_v1/trial.sh"
export QAMC_FR3_SCRIPT="$dir/trial.py"
if [[ "${1:-}" == "run" ]]; then
  export QAMC_FR3_SCRIPT="$dir/resume.py"
fi
exec bash -c "$(sed 's@script="$1/released_comparison.py"@script="$QAMC_FR3_SCRIPT"@' "$launcher")" "$launcher" "$@"
