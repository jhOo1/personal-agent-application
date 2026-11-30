#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONPATH="src:."
export PYTHONDONTWRITEBYTECODE=1
exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" \
  reports/qamc_contextual_match_v2_20261112/pcontext_task_advancement_v1/trial.py "$@"
