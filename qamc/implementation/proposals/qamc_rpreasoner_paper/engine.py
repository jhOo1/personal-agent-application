"""Paper-based RP-Reasoner mechanism, pending a frozen real-run protocol.

Own prompts and strict transport schema, not the incomplete generic repository
wrappers or a claimed literal author-template reproduction. No API on import.
"""
import random
from pathlib import Path

from qamc.common import sha
from qamc.pa.engine import Engine, raw_view

HERE = Path(__file__).resolve().parent
ARM = 'RPR_PAPER'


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


class RPReasonerPaperEngine(Engine):
    def run(self, task, arm):
        if arm != ARM:
            return super().run(task, arm)
        public = task.payload()
        estimates = {}
        for estimator in ('mle', 'ipe'):
            system = (HERE / (estimator + '.md')).read_text()
            value = self.g.object('rpr-paper/' + estimator + '/' + sha([task.uid, system, public]),
                                  system, public, lambda x: rankings(task, x), 8192)
            estimates[estimator] = value
        combined = aggregate(task, estimates['mle'], estimates['ipe'])
        # The published generator receives memories together with policy. Keep
        # Ignore content present here; physical filtering would be another arm.
        view = {**raw_view(task), 'preference_use_policy': [
            {'memory_id': v['memory_id'], 'policy': v['policy']} for v in combined]}
        system = (HERE / 'generator.md').read_text()
        answer = self.g.complete('rpr-paper/actor/' + sha([task.uid, system, view]), system, view, 4096)
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError('Empty paper-based generator answer')
        return {'arm': arm, 'answer': answer, 'view': view,
                'actor_request_hash': sha([system, view, 4096]),
                'estimators': estimates, 'aggregation': combined,
                'nominal_deployment_stages': 3, 'literal_author_prompt_replication': False}
