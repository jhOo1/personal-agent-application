#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 || ( $# == 2 && "$2" != "--common-table" ) ]]; then
  printf 'Usage: bash run.sh /path/to/original-research-checkout [--common-table]\n' >&2
  exit 2
fi
research=$(cd "$1" && pwd)
study=$(cd "$(dirname "$0")" && pwd)
archive="$study/../../reports/qamc_contextual_match_v2_20261112/benchpres_first_draw_reconciliation_v1"
foundation="$research/reports/qamc_contextual_match_v2_20261112/figure17_memgate_wide_v1/run.sh"
entry=replay_controls.py
if [[ ${2:-} == --common-table ]]; then entry=common_table.py; fi
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$1/../correspondence_selector_shortcut_v1:$base/demand_first_grounding_v1:$base/expression_capability_boundary_v1:$base/unified_development_panel_v1:$1/../routed_expert_extension_roster_v1:$base/routed_expert_extension_roster_v1:$PYTHONPATH"
  export QAMC_PERSISTBENCH_REPO="$PWD/literature/qamc_pa_v1/PersistBench"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  exec ../qamc/.venv/bin/python -B "$2/$3" "$PWD"
' "$foundation" "$archive" "$study" "$entry"
