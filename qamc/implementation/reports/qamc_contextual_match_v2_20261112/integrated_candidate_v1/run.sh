#!/usr/bin/env bash
set -euo pipefail
research=$(cd "${1:?pass the original research checkout}" && pwd)
study=$(cd "$(dirname "$0")" && pwd)
entry=${2:-verify.py}
case "$entry" in verify.py|entry.py|entry_render.py|verify_render.py|final_exposure_inventory.py|final_exposure_trial.py) ;; *) exit 2;; esac
foundation="$research/reports/qamc_contextual_match_v2_20261112/figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$1/../correspondence_selector_shortcut_v1:$base/demand_first_grounding_v1:$base/expression_capability_boundary_v1:$base/unified_development_panel_v1:$base/routed_expert_extension_roster_v1:$PYTHONPATH"
  export TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  export QAMC_PERSISTBENCH_REPO="${QAMC_PERSISTBENCH_REPO:-$PWD/literature/qamc_pa_v1/PersistBench}"
  exec ../qamc/.venv/bin/python -B "$1/$2" "$PWD" "${3:-}"
' "$foundation" "$study" "$entry" "${3:-}"
