#!/usr/bin/env bash
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
base="$study/../figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$1/trial.py" run
' "$base" "$study"
