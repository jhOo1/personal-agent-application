#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
# Use the original pinned optimizer and dependency environment.
runtime_setup=$(sed '$d' "$here/run.sh")
eval "$runtime_setup"
if [[ ${1:-} == verify ]]; then
  shift
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/verify_corrected.py" "$@"
fi
exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/recover_partition_cache.py" "$@"
