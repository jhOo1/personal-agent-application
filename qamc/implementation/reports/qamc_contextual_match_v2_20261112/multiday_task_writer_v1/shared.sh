#!/usr/bin/env bash
set -euo pipefail
research=$(cd "${1:?pass the original research checkout}" && pwd)
study=$(cd "$(dirname "$0")" && pwd)
foundation="$research/reports/qamc_contextual_match_v2_20261112/figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  exec ../qamc/.venv/bin/python -B "$1/shared_grade.py" "$PWD"
' "$foundation" "$study"
