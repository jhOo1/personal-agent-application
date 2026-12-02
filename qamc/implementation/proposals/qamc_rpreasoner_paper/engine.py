"""Paper-based RP-Reasoner mechanism, pending a frozen real-run protocol.

Own prompts and strict transport schema, not the incomplete generic repository
wrappers or a claimed literal author-template reproduction. No API on import.
"""
from pathlib import Path

from qamc.common import sha
from qamc.pa.engine import Engine, raw_view
from proposals.qamc_rpreasoner_paper.fusion import aggregate, rankings

HERE = Path(__file__).resolve().parent
ARM = 'RPR_PAPER'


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
