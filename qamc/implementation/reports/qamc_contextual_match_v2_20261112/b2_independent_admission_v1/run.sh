#!/usr/bin/env bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
prior="$dir/../b2_rpe_released_memadapter_v1/trial.sh"
export QAMC_ADMISSION_SCRIPT="$dir/trial.py"
launcher=$(sed 's|script="$1/released_comparison.py"|script="$QAMC_ADMISSION_SCRIPT"|' "$prior")
exec bash -c "$launcher" "$prior" "$@"
