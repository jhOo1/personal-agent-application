"""Verify four paired paths directly from the anonymous six-field grades."""
from collections import defaultdict


def verify(data):
    sums = [[0] * 6 for _ in range(4)]
    interactions = defaultdict(int)
    if len(data["rows"]) != data["complete"] or not 0 < data["complete"] <= data["enrolled"] <= data["assigned"]:
        raise ValueError("Invalid assigned and observed denominators")
    for row in data["rows"]:
        grades = row["scores"]
        if len(grades) != 4 or len({(cell[1],cell[3]) for cell in grades}) != 1:
            raise ValueError("Arms must share the same letter attributes")
        for i, cell in enumerate(grades):
            a, n, m, t, c, joint = cell
            if not (0 <= a <= n and 0 <= m <= t and 0 <= c <= 5 and joint == int(a == n and m == 0 and c == 5)):
                raise ValueError("Invalid joint-pass or component grades")
            for j, value in enumerate(cell):
                sums[i][j] += value
        interactions[str(row["profile"])] += grades[3][-1] - grades[1][-1] - grades[2][-1] + grades[0][-1]
    difference = [d - b - c + a for a,b,c,d in zip(*sums)]
    if (sums, difference, dict(interactions)) != (data["totals"], data["interaction"], data["joint_interaction_by_profile"]):
        raise ValueError("Factorial estimates differ from their underlying rows")
    return sums, difference
