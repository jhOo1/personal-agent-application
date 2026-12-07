#!/usr/bin/env bash
set -euo pipefail
research=$(cd "${1:?original checkout required}" && pwd)
study=$(cd "$(dirname "$0")" && pwd)
entry=${2:-measure.py}
case "$entry" in measure.py|extension_trial.py|audit_extension_trial.py|extension_external_grades.py) ;; *) exit 2;; esac
base="$research/reports/qamc_contextual_match_v2_20261112/figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  exec ../qamc/.venv/bin/python -B "$1/$2"
' "$base" "$study" "$entry"
