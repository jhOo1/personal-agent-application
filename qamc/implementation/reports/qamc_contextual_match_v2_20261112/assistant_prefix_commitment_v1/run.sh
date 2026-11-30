#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../.."
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="src:."
exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/qualify.py" "$@"
