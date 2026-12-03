#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$(git -C "$here" rev-parse --show-toplevel)"
export PYTHONDONTWRITEBYTECODE=1
python_bin=${QAMC_PYTHON:-../qamc/.venv/bin/python}
case "${1:-}" in
    prepare)
        "$python_bin" -B "$here/cached_draws.py"
        "$python_bin" -B "$here/opponent_history.py"
        "$python_bin" -B "$here/run_full.py" freeze
        "$python_bin" -B "$here/evaluate_full.py" freeze
        ;;
    run)
        exec "$python_bin" -Bu "$here/evaluate_full.py" run
        ;;
    *) echo 'Use prepare (offline) or run (registered dispatch).' >&2; exit 2 ;;
esac
