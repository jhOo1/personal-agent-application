#!/usr/bin/env bash
set -euo pipefail
research=$(cd "${1:?pass the original research checkout}" && pwd)
study=$(cd "$(dirname "$0")" && pwd)
mode=${2:-prepare}
case "$mode" in
  prepare) ;;
  run|recover|audit) ;;
  *) echo 'Use prepare for offline registration or run for execution.' >&2; exit 2 ;;
esac
export QAMC_PERSISTBENCH_REPO="${QAMC_PERSISTBENCH_REPO:-$research/literature/qamc_pa_v1/PersistBench}"
foundation="$research/reports/qamc_contextual_match_v2_20261112/figure17_memgate_wide_v1/run.sh"
entry=evaluate
if [[ "$mode" == "recover" || "$mode" == "audit" ]]; then entry="$mode"; fi
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$1/../correspondence_selector_shortcut_v1:$base/demand_first_grounding_v1:$base/expression_capability_boundary_v1:$base/unified_development_panel_v1:$base/routed_expert_extension_roster_v1:$PYTHONPATH"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  exec ../qamc/.venv/bin/python -B "$1/${3}.py" "$PWD" "$2"
' "$foundation" "$study" "$mode" "$entry"
