#!/usr/bin/env bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
bash -c '
  eval "$(sed "\$d" "$0")"
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" -B "$1/replay_general_one.py"
' "$dir/run.sh" "$dir"
