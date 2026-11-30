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
if [[ ${1:-} == opponents ]]; then
  shift
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/matched_opponents.py" "$@"
fi
if [[ ${1:-} == readout ]]; then
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/promotion_readout.py"
fi
if [[ ${1:-} == wire-audit ]]; then
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/optimizer_wire_audit.py"
fi
exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/recover_partition_cache.py" "$@"
