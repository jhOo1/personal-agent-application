#!/usr/bin/env bash
set -euo pipefail
audit_dir=$(cd "$(dirname "$0")" && pwd)
foundation="$audit_dir/../generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$1:$1/../b2_open_writer_contract_v1:$1/../b2_closed_writer_regression_v1:$1/../b2_capability_release_v1:$1/../b2_internal_composition_v1:$1/../b2_role_arbitration_v1:$1/../b2_internal_diet_influence_v1:$1/../diet_habit_action_expert_v1:$1/../demand_first_grounding_v1:$1/../expression_capability_boundary_v1:$1/../admitted_writer_factor_v1:$1/../admitted_writer_budget_v1:$1/../unified_development_panel_v1:$1/../routed_expert_extension_roster_v1:$PYTHONPATH"
  script="$1/closure_audit.py"
  if [[ "${2:-}" == plans ]]; then
    script="$1/verify_task_plans.py"
    shift
  fi
  shift
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$script" "$@"
' "$foundation" "$audit_dir" "$@"
