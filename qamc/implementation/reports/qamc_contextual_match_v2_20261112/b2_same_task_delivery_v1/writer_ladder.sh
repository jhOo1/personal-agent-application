#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../admitted_writer_factor_v1/summarize.sh"
export QAMC_LADDER="$here/writer_ladder.py"
script=$(sed 's@"$here/../admitted_writer_factor_v1/summarize.py"@"$QAMC_LADDER"@' "$base")
[[ "$script" == *'"$QAMC_LADDER"'* ]]
exec bash -c "$script" "$base"
