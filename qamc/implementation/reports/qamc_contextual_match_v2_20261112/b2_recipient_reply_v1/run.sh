#!/usr/bin/env bash
set -euo pipefail
reply_dir=$(cd "$(dirname "$0")" && pwd)
base="$reply_dir/../generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$1:$here/../b2_closed_writer_regression_v1:$here/../b2_internal_diet_influence_v1:$here/../expression_capability_boundary_v1:$here/../unified_development_panel_v1:$here/../routed_expert_extension_roster_v1:$PYTHONPATH"
  script="$1/trial.py"
  shift
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$script" "$@"
' "$base" "$reply_dir" "$@"
