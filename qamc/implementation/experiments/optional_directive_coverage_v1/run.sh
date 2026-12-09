#!/usr/bin/env bash
set -euo pipefail
research=$(cd "${1:?pass the original research checkout}" && pwd)
phase=${2:?pass inspect, prepare, or run}
output=${3:-}
study=$(cd "$(dirname "$0")" && pwd)
entry="$study/../../reports/qamc_contextual_match_v2_20261112/integrated_candidate_v1"
foundation="$research/reports/qamc_contextual_match_v2_20261112/figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  export QAMC_PERSISTBENCH_REPO="${QAMC_PERSISTBENCH_REPO:-$PWD/literature/qamc_pa_v1/PersistBench}"
  export PYTHONPATH="$1:$1/../correspondence_selector_shortcut_v1:$base/demand_first_grounding_v1:$base/expression_capability_boundary_v1:$base/unified_development_panel_v1:$base/routed_expert_extension_roster_v1:$PYTHONPATH"
  runner=${QAMC_PYTHON:-../qamc/.venv/bin/python}
  case "$3" in
    inspect) exec "$runner" -B "$2/directive_eligibility.py" "$PWD" ;;
    prepare|run) exec "$runner" -B "$2/trial.py" "$3" "$PWD" "${4:?pass a restricted output directory}" ;;
    *) exit 2 ;;
  esac
' "$foundation" "$entry" "$study" "$phase" "$output"
