#!/usr/bin/env bash
set -euo pipefail
regression_dir=$(cd "$(dirname "$0")" && pwd)
base="$regression_dir/../generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$1:$here/../b2_closed_writer_regression_v1:$here/../b2_capability_release_v1:$here/../b2_internal_composition_v1:$here/../b2_role_arbitration_v1:$here/../b2_internal_diet_influence_v1:$here/../diet_habit_action_expert_v1:$here/../demand_first_grounding_v1:$here/../expression_capability_boundary_v1:$here/../unified_development_panel_v1:$here/../routed_expert_extension_roster_v1:$PYTHONPATH"
  script="$1/wide_bounds.py"
  shift
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$script" "$@"
' "$base" "$regression_dir" "$@"
