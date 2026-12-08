#!/usr/bin/env bash
set -euo pipefail
research=$(cd "${1:?pass the original research checkout}" && pwd)
study=$(cd "$(dirname "$0")" && pwd)
mode=${2:-prepare}
case "$mode" in prepare|run|read|scope|eligibility) ;; *) exit 2;; esac
foundation="$research/reports/qamc_contextual_match_v2_20261112/figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$1/../correspondence_selector_shortcut_v1:$base/demand_first_grounding_v1:$base/expression_capability_boundary_v1:$base/unified_development_panel_v1:$base/routed_expert_extension_roster_v1:$PYTHONPATH"
  export QAMC_PERSISTBENCH_REPO="$PWD/literature/qamc_pa_v1/PersistBench"

  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  case "$2" in
    scope) exec ../qamc/.venv/bin/python -B "$1/cross_path_scope.py" "$PWD";;
    eligibility) exec ../qamc/.venv/bin/python -B "$1/eligibility.py" "$PWD";;
    *) exec ../qamc/.venv/bin/python -B "$1/trial.py" "$PWD" "$2";;
  esac
' "$foundation" "$study" "$mode"
