#!/usr/bin/env bash
set -euo pipefail
study_dir=$(cd "$(dirname "$0")" && pwd)
foundation="$study_dir/../generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$1/../b2_open_writer_contract_v1:$1:$here/../b2_closed_writer_regression_v1:$here/../b2_capability_release_v1:$here/../b2_internal_composition_v1:$here/../b2_role_arbitration_v1:$here/../b2_internal_diet_influence_v1:$here/../diet_habit_action_expert_v1:$here/../demand_first_grounding_v1:$here/../expression_capability_boundary_v1:$here/../admitted_writer_factor_v1:$here/../admitted_writer_budget_v1:$here/../unified_development_panel_v1:$here/../routed_expert_extension_roster_v1:$PYTHONPATH"
  case "$2" in
    freeze) exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$1/composition_policy.py" freeze ;;
    read) exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$1/composition_replay.py" ;;
    *) exit 2 ;;
  esac
' "$foundation" "$study_dir" "${1:?freeze or read required}"
