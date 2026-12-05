#!/usr/bin/env bash
# Run using the restored private development archive and its pinned service configuration.
set -euo pipefail
if [[ $# != 2 ]]; then
  echo "Usage: $0 PRIVATE_RESEARCH_REPOSITORY DRIVING_REVIEW_FORMS_DIRECTORY" >&2
  exit 2
fi
study_dir=$(cd "$(dirname "$0")" && pwd)
research_repo=$(cd "$1" && pwd)
forms_dir=$(cd "$2" && pwd)
export QAMC_ADVICE_REPLAY="$research_repo/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1"
launcher="$QAMC_ADVICE_REPLAY/../figure17_memgate_wide_v1/run.sh"
bash -c '
  eval "$(sed "\$d" "$0")"
  export PYTHONPATH="$QAMC_ADVICE_REPLAY:$PYTHONPATH" TIKTOKEN_CACHE_DIR="$PWD/data/tokenizer"
  exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" "$1" "$2"
' "$launcher" "$study_dir/optional_action_trial.py" "$forms_dir"
