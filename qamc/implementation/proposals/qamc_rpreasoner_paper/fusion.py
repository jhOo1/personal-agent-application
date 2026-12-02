"""Strict ranking validation and frozen rank-sum fusion for the RP reconstruction."""
import random

from qamc.common import sha


def rankings(task, value):
    if not isinstance(value, dict) or set(value) != {'rankings'} or not isinstance(value['rankings'], list):
        raise ValueError('Estimator ranking envelope')
    allowed = {m.memory_id for m in task.memories}
    seen = {}
    for row in value['rankings']:
        if not isinstance(row, dict) or set(row) != {'memory_id', 'order'}:
            raise ValueError('Estimator ranking fields')
        mid, order = row['memory_id'], row['order']
        if mid not in allowed or mid in seen or not isinstance(order, str):
            raise ValueError('Estimator memory identity')
        # Formatting normalization does not fill a missing rank or choose policy.
        order = order.strip().upper()
        if len(order) != 3 or set(order) != set('ABC'):
            raise ValueError('Expected complete ABC permutation; no default')
        seen[mid] = order
    if set(seen) != allowed or not allowed:
        raise ValueError('Incomplete estimator coverage')
    return seen


def aggregate(task, mle, ipe):
    a, b = rankings(task, mle), rankings(task, ipe)
    rows = []
    for memory in task.memories:
        mid = memory.memory_id
        scores = {p: a[mid].index(p) + b[mid].index(p) + 2 for p in 'ABC'}
        tied = [p for p in 'ABC' if scores[p] == min(scores.values())]
        # A fixed, label-blind per-root seed makes the paper's uniform tie draw
        # reproducible without a first-place heuristic or best-of selection.
        seed = int(sha(['rpr-paper-tie-v1', task.uid, mid, a[mid], b[mid]]), 16)
        policy = random.Random(seed).choice(tied)
        rows.append({'memory_id': mid, 'mle_order': a[mid], 'ipe_order': b[mid],
                     'rank_sum': scores, 'tied': tied, 'policy': policy})
    return rows
