"""Bound role-sensitive gains on the frozen 150-task RPEval intersection."""

import ast
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
import json
from pathlib import Path
import re
from runpy import run_path
import sys


REPORTS = Path(__file__).resolve().parents[2] / "reports/qamc_contextual_match_v2_20261112"
LEAGUE = REPORTS / "integrated_external_league_v1"
PUBLIC_REPLAY = REPORTS / "frozen_public_replay_v1"
TRACKS = ("Detailed", "Figure14")
ROLES = ("A", "B", "C")
OPPONENTS = ("ipec_fig17", "rp", "memadapter", "memgate_fig17")


def roles(card):
    frames = card["score_frames"]
    detailed = frames["DetailedJudge"]["messages"][1]["content"]
    figure = frames["Figure14Judge"]["messages"][1]["content"]
    labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", detailed)
    figure_labels = re.findall(r"<Intent>\s*([ABC]+)\s*</Intent>", figure)
    personas, = re.findall(r"^【Persona】[:：]\s*(.+)$", detailed, re.M)
    figure_personas, = re.findall(r"<Preferences>\s*(.*?)\s*</Preferences>", figure, re.S)
    if (set(figure_labels) != {labels} or len(labels) != card["positions"]
            or ast.literal_eval(personas) != ast.literal_eval(figure_personas)
            or len(ast.literal_eval(personas)) != len(labels)):
        raise ValueError("RPEval score frames disagree on author roles or source order")
    return Counter(labels)


def replay():
    sys.path.insert(0, str(LEAGUE))
    output = StringIO()
    with redirect_stdout(output):
        archive = run_path(str(LEAGUE / "league.py"))
    expected = json.loads((LEAGUE / "RESULTS.json").read_bytes())
    if json.loads(output.getvalue()) != expected:
        raise ValueError("Frozen league verification differs")
    rows = []
    for uid, scores in archive["paired_rows"].items():
        card = archive["cards"][uid]
        labels = roles(card)
        if card["domain"] != "RPEval" or archive["rescue"]["cards"][uid]["partition"] != "development":
            raise ValueError("Non-development RPEval input")
        if any(type(m) is not int or not 0 <= m <= sum(labels.values())
               for pair in scores.values() for m in pair):
            raise ValueError("Invalid frozen Match totals")
        rows.append((labels, scores))
    if (len(rows), sum(sum(labels.values()) for labels, _ in rows)) != (150, 818):
        raise ValueError("Frozen intersection changed")
    ipec_rows = sorted([*(labels[r] for r in ROLES), *scores["integrated"], *scores["ipec_fig17"]]
                       for labels, scores in rows)
    if ipec_rows != json.loads((PUBLIC_REPLAY / "ADVICE_ROLE_ROWS.json").read_bytes()):
        raise ValueError("Frozen role projection changed")
    return rows


def at_extreme(labels, matched, weights, reverse):
    # Scores only identify how many positions pass. A linear sum is minimized
    # (maximized) by filling positions with the lowest (highest) weight first.
    result = Fraction(0)
    for role in sorted(ROLES, key=weights.__getitem__, reverse=reverse):
        count = min(matched, labels[role])
        matched -= count
        result += count * weights[role]
    if matched:
        raise ValueError("Match exceeds available preference positions")
    return result


def extrema(rows, arm, index, weights):
    return [sum(at_extreme(labels, scores[arm][index], weights, reverse)
                for labels, scores in rows) for reverse in (False, True)]


def compare(rows, index, opponent, weights):
    qlow, qhigh = extrema(rows, "integrated", index, weights)
    olow, ohigh = extrema(rows, opponent, index, weights)
    return {"entry": [qlow, qhigh], "opponent": [olow, ohigh],
            "net": [qlow - ohigh, qhigh - olow]}


def percent(values):
    return [round(float(x * 100), 4) for x in values]


def analyze(rows):
    totals = sum((labels for labels, _ in rows), Counter())
    total = sum(totals.values())
    applicable = totals["B"] + totals["C"]
    weights = {
        "micro": {r: Fraction(1, total) for r in ROLES},
        "equal_a_b_c": {r: Fraction(1, 3 * totals[r]) for r in ROLES},
        "half_weight_applicable": {"A": Fraction(1, 2 * totals["A"]),
                                   "B": Fraction(1, 2 * applicable), "C": Fraction(1, 2 * applicable)},
        "applicable_only": {"A": 0, "B": Fraction(1, applicable), "C": Fraction(1, applicable)},
    }
    results = {}
    for opponent in OPPONENTS:
        results[opponent] = {}
        for index, track in enumerate(TRACKS):
            subsets = {subset: compare(rows, index, opponent, {r: int(r in subset) for r in ROLES})
                       for subset in ("A", "B", "C", "BC")}
            lower_bc = subsets["BC"]["net"][0]
            overall = sum(scores["integrated"][index] - scores[opponent][index] for _, scores in rows)
            low_bc_rate = Fraction(lower_bc, applicable)
            linked_a_rate = Fraction(overall - lower_bc, totals["A"])
            critical = linked_a_rate / (linked_a_rate - low_bc_rate) if lower_bc < 0 else Fraction(1)
            results[opponent][track] = {
                "matched_count_bounds": {subset: {arm: [int(x) for x in vals]
                                                   for arm, vals in row.items()}
                                         for subset, row in subsets.items()},
                "weighted_net_pp_bounds": {name: percent(compare(rows, index, opponent, w)["net"])
                                            for name, w in weights.items()},
                "applicable_weight_at_zero_lower_margin_percent": percent([critical])[0],
            }
    return {"tasks": len(rows), "positions_by_role": dict(totals), "bounds": results, "new_requests": 0}


if __name__ == "__main__":
    print(json.dumps(analyze(replay()), indent=2, sort_keys=True))
