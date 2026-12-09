"""Count exact deployment requests affected by withholding only soft role directives."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
REPORTS = HERE.parents[1] / "reports/qamc_contextual_match_v2_20261112"


def structured_input(wire):
    if not wire or len(wire["messages"]) != 2 or wire["messages"][-1]["role"] != "user":
        return None
    try:
        packet = json.loads(wire["messages"][-1]["content"])
    except ValueError:
        return None
    if not isinstance(packet, dict) or set(packet) != {"task", "task_expert", "history", "uses"}:
        return None
    if not isinstance(packet["uses"], dict) or not isinstance(packet["history"], list):
        raise ValueError("Invalid compiled evidence input")
    return packet


def affected_packet(packet, sources):
    positions = packet["uses"].get("influence", {}).get("positions", {})
    if not isinstance(positions, dict):
        raise ValueError("Unexpected influence structure")
    admitted = {s["memory_id"]: s for s in packet["history"]}
    candidates = {s["memory_id"]: s for s in sources}
    if not admitted.keys() <= candidates.keys() or any(s != candidates[i] for i, s in admitted.items()):
        raise ValueError("Wide replay admitted non-original evidence")
    optional = {i for i, role in positions.items() if role == "B" and i in admitted}
    if not optional:
        return None
    dominant = {i for i, role in positions.items() if role == "C" and i in admitted}
    return optional, dominant


def replay(research):
    sys.path[:0] = [str(REPORTS / "integrated_candidate_v1")]
    # The pinned replay launches its own exact terminal-request fixtures and expects argv[1].
    sys.argv[:] = [sys.argv[0], str(research)]
    with redirect_stdout(StringIO()):
        deployment = run_path(str(REPORTS / "integrated_candidate_v1/verify.py"))
        league = run_path(str(REPORTS / "integrated_external_league_v1/league.py"))
    return deployment, league


def audit(research):
    deployment, league = replay(research)
    cards, terminal, wires = (deployment[key] for key in ("cards", "terminal", "terminal_wires"))
    rpe = league["paired_rows"]
    dims = ("detailed", "figure14")
    outcomes, groups = defaultdict(Counter), defaultdict(set)
    types, same_case_potential = Counter(), Counter()
    for uid, card in cards.items():
        domain = card["domain"]
        counts = outcomes[domain]
        counts["assigned"] += 1
        wire = wires[terminal[uid][1]]
        if deployment["sha"](wire) != terminal[uid][1]:
            raise ValueError("A terminal input does not match its replay digest")
        packet = structured_input(wire)
        if packet is None:
            continue
        if packet["task"] != card["task"]:
            raise ValueError("Current structured input changed the evaluation task")
        counts["compiled"] += 1
        target = affected_packet(packet, card["sources"])
        if target is None:
            continue
        optional, dominant = target
        groups[domain].add(card["group"])
        counts["triggered"] += 1
        counts["with_retained_driving_directive"] += int(bool(dominant))
        counts["removed_optional_directives"] += len(optional)
        types[f"{domain}/{card['stratum']}"] += 1
        if uid in rpe:
            counts["common_scored"] += 1
            n = card["positions"]
            base = rpe[uid]["integrated"]
            for dim, actual in zip(dims, base, strict=True):
                counts[f"{dim}_recorded"] += actual
                counts[f"{dim}_ceiling_net"] += n - actual
            same_case_potential["can_gain_on_both"] += int(all(actual < n for actual in base))
            same_case_potential["archived_alternative_gains_on_both"] += int(any(
                all(new > old for new, old in zip(alt, base, strict=True))
                for name, alt in rpe[uid].items() if name != "integrated"))
    if {domain: row["assigned"] for domain, row in outcomes.items()} != {"RPEval":151, "BenchPreS":31, "PersistBench":34}:
        raise ValueError("The deployment roster changed")
    return {"domains": {domain: dict(row, source_groups=len(groups[domain])) for domain, row in outcomes.items()},
            "triggered_tasks_by_development_stratum": dict(types),
            "same_case_rpe_headroom_on_common_archive": dict(same_case_potential),
            "new_model_requests": 0}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.research.resolve()), indent=2, sort_keys=True))
