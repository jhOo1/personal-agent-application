#!/usr/bin/env bash
# Run only after separate authorization to consume this exact independent roster.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
archive=$(git -C "$here" rev-parse --show-toplevel)
root=$(cd "${1:?supply restored research repository}" && pwd)
base=reports/qamc_contextual_match_v2_20261112
private="$root/runs/qamc_contextual_match_v2_20261112/formal_single_first_read_v1/private"
frozen=e12d494a5683ae228120c751772767d377fb8c15
implementation=qamc/implementation
umask 077
if [[ ! -f "$private/ROSTER.json" ]]; then
    PYTHONDONTWRITEBYTECODE=1 python3 "$here/formal_roster.py" "$root" "$private"
fi
dirs=("$implementation/src" "$implementation/proposals")
for component in b2_packet_state_policy_v1 b2_packet_writer_cross_v1 b2_diet_query_specialist_replay_v1 b2_decision_need_v1 ipe_admitted_generalist_v1 ipe_lazy_execution_v1 diet_habit_action_expert_v1; do
    dirs+=("$implementation/$base/$component")
done
mkdir -p "$private/snapshot"
git -C "$archive" archive "$frozen" -- "${dirs[@]}" | tar -x -C "$private/snapshot"
cd "$root"
# Retain the historical dispatcher's import order for the private transport.
eval "$(sed -n '/^base=/,$p' "$base/scoped_constructive_planning_v1/run.sh" | sed '$d')"
export PYTHONPATH="$base/scoped_constructive_planning_v1:$PYTHONPATH"
exec "${QAMC_PYTHON:-../qamc/.venv/bin/python}" -B -u "$here/formal_run.py"
