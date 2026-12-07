#!/usr/bin/env bash
set -euo pipefail
research=$(cd "${1:?original research checkout}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
launcher="$research/reports/qamc_contextual_match_v2_20261112/b2_fixed_answer_siblings_v1/run.sh"
script=$(sed 's|script="$1/compare.py"|script="$QAMC_WITNESS_ENTRY"|' "$launcher")
QAMC_WITNESS_ENTRY="$here/audit.py" bash -c "$script" "$launcher"
