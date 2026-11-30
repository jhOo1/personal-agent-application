#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
reports=reports/qamc_contextual_match_v2_20261112
export PYTHONPATH="src:.:$reports/pcontext_task_advancement_v1"
export PYTHONDONTWRITEBYTECODE=1
exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$reports/pcontext_task_advancement_v2/trial_v2.py" "$@"
