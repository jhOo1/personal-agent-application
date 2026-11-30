#!/usr/bin/env bash
set -euo pipefail
base=reports/qamc_contextual_match_v2_20261112
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="src:.:$base/action_benchmark_qualification_v1"
exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$base/historical_parameter_execution_v1/first_action.py" "$@"
