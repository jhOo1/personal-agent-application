#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
sibling="$here/../b2_fixed_answer_siblings_v1/run.sh"
launcher=$(sed 's|script="$1/compare.py"|script="$1/../persist_source_exchange_v1/run.py"|' "$sibling")
exec bash -c "$launcher" "$sibling" "$@"
