#!/usr/bin/env bash
set -euo pipefail
runner_dir=$(cd "$(dirname "$0")" && pwd)
base="$runner_dir/../generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$here/../expression_capability_boundary_v1:$here/../unified_development_panel_v1:$here/../routed_expert_extension_roster_v1:$PYTHONPATH"
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/../expression_deletion_control_v1/summarize_expression_deletion.py" "$@"
' "$base" "$@"
