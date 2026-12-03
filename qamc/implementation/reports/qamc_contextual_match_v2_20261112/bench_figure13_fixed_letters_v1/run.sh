#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
sibling="$here/../b2_fixed_answer_siblings_v1/run.sh"
launcher=$(sed 's|script="$1/compare.py"|script="$1/../bench_figure13_fixed_letters_v1/check_letters.py"|' "$sibling")
exec bash -c "$launcher" "$sibling" "$@"
