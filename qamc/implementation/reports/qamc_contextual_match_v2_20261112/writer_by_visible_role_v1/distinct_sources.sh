#!/usr/bin/env bash
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
base="$study/../figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  export PYTHONPATH="$1/../b2_diet_query_specialist_replay_v1:$PYTHONPATH"
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" -B "$1/distinct_sources.py"
' "$base" "$study"
