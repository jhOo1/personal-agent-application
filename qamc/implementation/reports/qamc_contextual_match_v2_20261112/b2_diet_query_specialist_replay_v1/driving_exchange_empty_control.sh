#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$here/../b2_diet_query_specialist_replay_v1/driving_exchange_empty_control.py" "$@"
' "$base" "$@"
