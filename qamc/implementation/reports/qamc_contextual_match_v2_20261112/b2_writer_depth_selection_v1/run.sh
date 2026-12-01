#!/usr/bin/env bash
set -euo pipefail
trial_dir=$(cd "$(dirname "$0")" && pwd)
foundation="$trial_dir/../generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  script="$1/select_depth.py"
  shift
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$script" "$@"
' "$foundation" "$trial_dir" "$@"
