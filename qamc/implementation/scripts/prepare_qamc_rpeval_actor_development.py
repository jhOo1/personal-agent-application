"""Audit the old48 published-profile development rows and exact cached frames."""
import json
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts'),str(ROOT)]
from qamc.common import sha
from qamc.pa.core import digest,compile_view
from qamc.pa.experiment import load_task
from qamc.pa import rpeval_scoring as scoring
from qamc.transport_helpers import atomic_json
from proposals.qamc_rpeval_actor_development.cache import inventory,exact,JUDGE_SYSTEM
from run_qamc_fixed_evidence_actor import prompts,fh

OUT=ROOT/'reports/qamc_rpeval_actor_development'
PARENT=ROOT/'reports/qamc_recipient_admission'
OLD_RUN=ROOT/'runs/qamc_recipient_admission/execution'


@lru_cache(None)
def read(path):return json.loads(Path(path).read_text())


def body(system,user,cap):
    return {'model':'qwen3.8-flash','messages':[{'role':'system','content':system},
        {'role':'user','content':user if isinstance(user,str) else json.dumps(user,ensure_ascii=False)}],
        'temperature':0,'max_tokens':cap,'stream':True,'stream_options':{'include_usage':True}}


def main():
    source=read(PARENT/'PLAN.json');cases=[c for c in source['cases'] if c['benchmark']=='rpeval']
    rubrics=scoring.load_rubrics(ROOT/'literature/qamc_pa_v1/RPEval/prompts/prompts_715.py')
    rows=[];wanted=set();files={}
    for c in cases:
        task=load_task(ROOT,c);public=read(ROOT/c['public_path']);reference=read(ROOT/c['evaluation_path'])
        assert digest(reference)==c['evaluation_hash'] and fh(ROOT/c['source_file'])==c['source_sha256']
        raw=read(ROOT/c['source_file'])[c['row_index']]
        values=raw['implicit_persona' if c['track'].startswith('implicit') else 'persona']
        values=values if isinstance(values,list) else [values]
        assert task.query==raw['question'] and [m.text for m in task.memories]==values
        path=OLD_RUN/'outcomes'/sha(c['uid'])[:24]/'CF1.json';old=read(path)
        assert old['pipeline_status']=='OK' and old['answer_status']=='OK' and not old['fallback']
        assert compile_view(task,old['selection'],'V1')==old['view']
        requests={m:body(p,old['view'],4096) for m,p in prompts().items()}
        multi=isinstance(reference['persona'],list)
        judge=body(JUDGE_SYSTEM,scoring.judge_prompt(rubrics,reference,old['answer'],multi),2048)
        wanted.update(sha(v) for v in requests.values());wanted.add(sha(judge))
        rows.append({'uid':c['uid'],'case':c,'view':old['view'],'baseline_outcome':old,
            'actor_requests':requests,'baseline_Judge_request':judge})
        for p in [path,ROOT/c['public_path'],ROOT/c['evaluation_path'],ROOT/c['source_file']]:
            files[str(p.relative_to(ROOT))]=fh(p)
    assert len(rows)==48
    index=inventory(ROOT,wanted)
    for row in rows:
        row['baseline_Actor_cache']=exact(ROOT,index,row['actor_requests']['ORIGINAL'],answer=row['baseline_outcome']['answer'])
        if row['baseline_Actor_cache']['state']!='EXACT_SUCCESS':raise ValueError('Baseline Actor wire unbound: '+row['uid'])
        row['baseline_Judge_cache']=exact(ROOT,index,row['baseline_Judge_request'],
            judge_object=(row['baseline_outcome'].get('score') or {}).get('raw_judge'))
        row['new_method_cache']={m:exact(ROOT,index,row['actor_requests'][m]) for m in ('STRONG','BOUNDED')}
        for cache in [row['baseline_Actor_cache'],row['baseline_Judge_cache'],*row['new_method_cache'].values()]:
            if cache['state']=='EXACT_SUCCESS':
                for key in ('request_path','response_path'):
                    p=ROOT/cache['chosen'][key];files[str(p.relative_to(ROOT))]=fh(p)
    summary={'new_model_calls':0,'published_profile_rows_checked':48,
        'cohorts':dict(Counter(c['allocation_cohort'] for c in cases)),
        'tracks':dict(Counter(c['track'] for c in cases)),
        'manifest_query_lineage_groups':len({c['query_lineage_hash'] for c in cases}),
        'baseline_Actor_frames_bound':sum(r['baseline_Actor_cache']['state']=='EXACT_SUCCESS' for r in rows),
        'baseline_Judge_frames_bound':sum(r['baseline_Judge_cache']['state']=='EXACT_SUCCESS' for r in rows),
        'baseline_strict_scores':sum(r['baseline_outcome']['score_status']=='OK' for r in rows),
        'new_method_cache_states':{m:dict(Counter(r['new_method_cache'][m]['state'] for r in rows)) for m in ('STRONG','BOUNDED')},
        'legacy_ledgers_audited':index['legacy_ledgers_checked'],'schema_skips':index['schema_skips'],
        'new_Store_or_confirmation':False,'independent_confirmation':False,'human_reviews':0,
        'actor_and_Judge_envelopes_are_separately_frozen':True,'old_failed_scores_not_rejudged':True,
        'file_sha256':files}
    OUT.mkdir(parents=True,exist_ok=True)
    summary['preparation_revision']='v2: preserve metadata-only earlier claims; no model dispatch or data change'
    for name,value in [('INPUT_AUDIT_V2.json',summary),('CACHE_INDEX_V2.json',index),('FROZEN_BASELINES_V2.json',rows)]:
        p=OUT/name
        if p.exists():assert json.loads(p.read_text())==value,'Frozen preparation drift'
        else:atomic_json(p,value)
    assert all(fh(ROOT/p)==h for p,h in files.items())
    print(json.dumps({k:v for k,v in summary.items() if k!='file_sha256'},ensure_ascii=False))


if __name__=='__main__':main()
