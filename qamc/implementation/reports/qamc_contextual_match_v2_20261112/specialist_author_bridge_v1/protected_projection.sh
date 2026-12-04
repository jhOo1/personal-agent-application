#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
sibling="$here/../b2_fixed_answer_siblings_v1/run.sh"
launcher=$(sed 's|script="$1/compare.py"|script="$1/../specialist_author_bridge_v1/protected_projection.py"|' "$sibling")
exec bash -c "$launcher" "$sibling" "$@"
