#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
# Reuse the frozen runner's dependency and interpreter setup without running its CLI.
runtime_setup=$(sed '$d' "$here/run.sh")
eval "$runtime_setup"
exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/promotion.py" "$@"
