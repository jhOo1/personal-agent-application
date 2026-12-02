"""Public-input adapter for the unchanged, previously run RPR mechanism.

Only estimation/generation bodies are built here. No scoring reference,
retrieval, Store update, cache choice or service client is accepted.
"""
from qamc.common import sha
from qamc.pa.engine import raw_view
from proposals.qamc_rpreasoner_paper.engine import aggregate
from prepare_qamc_rpeval_actor_development import body


def estimator_requests(task,prompts):
    public=task.payload()
    return {name:body(prompts[name],public,8192) for name in ('mle','ipe')}


def generator_request(task,prompts,mle,ipe):
    # Preserve the old per-root tie seed and complete original sources. Ignore
    # is a generator policy in this comparator, never physical source deletion.
    combined=aggregate(task,mle,ipe)
    view={**raw_view(task),'preference_use_policy':[
        {'memory_id':v['memory_id'],'policy':v['policy']} for v in combined]}
    return {'aggregation':combined,'view':view,'request':body(prompts['generator'],view,4096)}
