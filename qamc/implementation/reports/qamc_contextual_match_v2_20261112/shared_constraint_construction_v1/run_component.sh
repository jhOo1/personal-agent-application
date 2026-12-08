#!/usr/bin/env bash
set -eo pipefail
test -n "$1"
research=$(cd "$1" && pwd)
study=$(cd "$(dirname "$0")" && pwd)
foundation="$research/reports/qamc_contextual_match_v2_20261112/verified_option_replacement_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  exec ../qamc/.venv/bin/python -B "$1/component_trial.py" "$PWD" "$2"
' "$foundation" "$study" "$2"
