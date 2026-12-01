#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$here/../b2_internal_diet_influence_v1:$here/../diet_habit_action_expert_v1:$here/../demand_first_grounding_v1:$here/../expression_capability_boundary_v1:$here/../unified_development_panel_v1:$here/../routed_expert_extension_roster_v1:$PYTHONPATH"
  script=arbitration.py
  if [[ "${1:-}" == trial ]]; then script=overlap_trial.py; shift; fi
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/../b2_role_arbitration_v1/$script" "$@"
' "$base" "$@"
