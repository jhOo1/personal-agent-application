#!/usr/bin/env bash
# Run from the public archive with the restored original research checkout as argument.
set -euo pipefail
research=$(cd "${1:?pass the restored research checkout}" && pwd)
script=$(cd "$(dirname "$0")" && pwd)/scope_trial.py
env_script="$research/reports/qamc_contextual_match_v2_20261112/generalist_compute_control_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$base/demand_first_grounding_v1:$base/expression_capability_boundary_v1:$base/unified_development_panel_v1:$base/routed_expert_extension_roster_v1:$PYTHONPATH"
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" -P "$1" .
' "$env_script" "$script"
