#!/usr/bin/env bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
foundation="$dir/../generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONDONTWRITEBYTECODE=1
  for dep in b2_writer_depth_selection_v1 b2_empty_task_compiler_v1 b2_open_writer_contract_v1 b2_closed_writer_regression_v1 b2_capability_release_v1 b2_internal_composition_v1 b2_role_arbitration_v1 b2_internal_diet_influence_v1 diet_habit_action_expert_v1 demand_first_grounding_v1 expression_capability_boundary_v1 admitted_writer_factor_v1 admitted_writer_budget_v1 unified_development_panel_v1 routed_expert_extension_roster_v1; do
    PYTHONPATH="$1/../$dep:$PYTHONPATH"
  done
  export PYTHONPATH="$1/../b2_fixed_content_closure_v1:$1/../b2_empty_native_delivery_v1:$1:$PYTHONPATH"
  script="$1/compare.py"
  shift
  if [[ "${1:-}" == "completion" ]]; then
    script="$(dirname "$script")/completion.py"
    shift
  fi
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" -B "$script" "$@"
' "$foundation" "$dir" "$@"
