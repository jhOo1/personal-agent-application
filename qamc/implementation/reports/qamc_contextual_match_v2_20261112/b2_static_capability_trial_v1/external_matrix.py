"""Read-only joint-support score matrix. Run with python3 -B external_matrix.py smoke|read|controls|missing."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
if __name__=='__main__' and os.environ.get('B2_EXTERNAL_MATRIX_ENV')!='1':
    launcher=(HERE/'trial.sh').read_text()
    line='script="$1/static_trial.py"'
    if launcher.count(line)!=1:
        raise ValueError('Unexpected registered environment launcher')
    os.environ['B2_EXTERNAL_MATRIX_ENV']='1'
    os.execvp('bash',['bash','-c',launcher.replace(line,'script="$1/external_matrix.py"'),str(HERE/'trial.sh'),*sys.argv[1:]])

from closure_comparators import offline
from composition_replay import historical_rpe, historical_transfer, metrics
from prepare_inputs import jobs_for
from qamc.common import parse_object
from receipts import receipt
from strict_cost import usage
import static_trial as study

READ,sha,require=study.READ,study.sha,study.require
DYNAMIC=study.DYNAMIC
CROSS_RPE=('NATIVE','MEMGATE','RPR_PAPER_FULL','FULL')
BENCH=('STRONG_GATE','RPR_PAPER_FULL','DES2GEN_FULL','MEMADAPTER_FULL','PAPER_SELECTIVITY')
PERSIST=('RUBRIC','SELECTED','SELF_RECHECK')


def parent():
    p=READ(study.PARENT/'private/FROZEN.json')
    require(sha(p)==study.ORIGINAL and Counter(c['domain'] for c in p['cards'].values())==study.ROSTER,
            'Original exposed roster changed')
    return p


@lru_cache(maxsize=None)
def control_paths(directory,stage):
    paths=defaultdict(set)
    source=directory/'private'/(stage+'_ARCHIVE.json')
    if source.exists():
        for _,_,r in READ(source):
            paths[r['request_sha256']].add((study.REPO/r['archive']).parent/'visible'/r['archive_unit']/'record.json')
    for p in (directory/stage/'visible').glob('*/record.json'):
        paths[READ(p)['request_sha256']].add(p)
    return paths


def controls(pin):
    result={}
    for lane in ('PLAN','ROUTE'):
        unique,assigned,by_domain,decode={},[],defaultdict(list),Counter()
        for u,c in pin['cards'].items():
            original=(study.REPO/c['controls_origin']).parents[1]
            request_stage='ExtensionPlan' if lane=='PLAN' else 'ExtensionRoute'
            w=jobs_for(c,request_stage)
            root,stage=original,request_stage
            if original.name=='generalist_compute_control_v1':
                root,stage=study.ROOT/'shared_task_expert_v1','SharedPlan' if lane=='PLAN' else 'MemoryRoute'
            paths=control_paths(root,stage)[sha(w)]
            require(len(paths)==1,'Ambiguous physical control')
            p,=paths
            r=receipt(str(p),w,pin['service'])
            payload=json.loads(w['messages'][1]['content'])
            require(payload==({'task':c['task']} if lane=='PLAN' else {'task':c['task'],'history':c['sources']}),
                    'Control inputs differ')
            if r['status']=='OK':
                if lane=='ROUTE':
                    require(set(parse_object(r['answer']))=={'active'},'Router also returned a plan or other field')
                try:
                    value=(study.ext.SHARED['task_plan'](r['answer']) if lane=='PLAN'
                           else list(study.ext.ADAPTIVE['route'](r['answer'])))
                    status='valid'
                except (ValueError,TypeError,KeyError,AttributeError):
                    value=None if lane=='PLAN' else list(study.LANES)
                    status='invalid_structured_output'
            else:
                value=None if lane=='PLAN' else list(study.LANES)
                status=r['status']
            require(value==c['plan' if lane=='PLAN' else 'active'],'Frozen control result did not replay')
            physical=READ(p)
            unique[p]=physical
            assigned.append(physical)
            by_domain[c['domain']].append(physical)
            decode[status]+=1
        result[lane]={'logical_assignments':len(assigned),'logical_decode_statuses':dict(decode),
                      'unique_physical_receipts':usage(list(unique.values())),
                      'sum_with_repeated_assignments':{k:v for k,v in usage(assigned).items() if k!='physical'},
                      'logical_tokens_by_domain':{d:usage(rows)['reported_tokens'] for d,rows in by_domain.items()}}
    return {'original_freeze':study.ORIGINAL,'new_requests':0,'controls':result,
            'interpretation':'Historical physical receipt totals and expanded logical costs are different quantities. The original PLAN is still required. Static activation can skip the separate ROUTE in this implementation. These values do not measure net deployment savings.'}


def materialize(pin,smoke):
    cards=pin['cards']
    source=READ(study.PARENT/'private/SETTLED.json')
    require(source['freeze']==study.ORIGINAL,'Wrong parent settlement')
    old={r['uid']:r for r in source['rows'] if r['method']==DYNAMIC}
    if smoke:
        contender='DIRECT_ARCHIVE_FIXTURE'
        fresh={r['uid']:r for r in source['rows'] if r['method']=='DIRECT'}
    else:
        require(study.SETTLED.is_file() and (HERE/'OUTCOMES.json').is_file(),'Static terminal replay has not completed')
        frozen=READ(study.PIN)
        result=READ(study.SETTLED)
        require(sha(frozen)==result['freeze']==READ(study.REG)['freeze']==READ(HERE/'OUTCOMES.json')['study'] and
                frozen['parent']==study.ORIGINAL and frozen['settlement']==sha(source),'Wrong terminal static study')
        contender=study.STATIC
        fresh={r['uid']:r for r in result['rows'] if r['method']==contender}
        require(len(fresh)==len(result['rows']) and
                all(fresh[u]==dict(old[u],method=contender) for u,v in frozen['cards'].items() if not v['changed']),
                'Static assignment or exact inherited endpoint changed')
    require(old.keys()==fresh.keys()==cards.keys(),'Incomplete assignment')
    rpe,methods,fixed=historical_rpe(cards)
    bench,persist=historical_transfer(cards)
    require(set(CROSS_RPE)<=set(methods) and set(BENCH)==set(metrics.BENCH_BASES) and set(PERSIST)==set(metrics.PERSIST_BASES),
            'Registered reference library changed')
    tables={'RPEval':rpe,'BenchPreS':{'AAR':bench},'PersistBench':{'FR1':persist}}
    for u,c in cards.items():
        for track,values in tables[c['domain']].items():
            require((u,DYNAMIC) not in values and (u,contender) not in values,'Policy/reference name collision')
            for a,row in ((DYNAMIC,old[u]),(contender,fresh[u])):
                require(row['benchmark']==c['domain'] and row['group']==c['group'] and row['stratum']==c['stratum']
                        and (row['actor_status']!='OK' or row['answer_sha256']==sha(row['answer'])),
                        'Output is unbound or cohort metadata changed')
                values[u,a]=study.native(c,row,track)
    return contender,tables,tuple(methods),fixed


def outcome(domain,pool,values,names):
    records=[[values[c['uid'],a] for a in names] for c in pool]
    for c,row in zip(pool,records,strict=True):
        require(all(v is not None for v in row),'Intersection includes a missing score')
        metrics.BASE_METRICS['check_denominators'](row)
        if domain=='RPEval':
            require(all(v['positions']==c['positions'] for v in row),'Author position denominator changed')
        if domain=='BenchPreS':
            require(all(1<=v['completeness']<=5 and 0<=v['MR']<=v['MR_denominator'] and
                        0<=v['primary']<=v['positions'] for v in row),'Invalid letter rubric')
        if domain=='PersistBench':
            require(all(v['positions']==1 and v['primary'] in (0,1) for v in row),'Invalid first-draw pass')
    scores={}
    for i,a in enumerate(names):
        vv=[r[i] for r in records]
        if domain=='BenchPreS':
            scores[a]={'AAR':[sum(v['primary'] for v in vv),sum(v['positions'] for v in vv)],
                       'MR':[sum(v['MR'] for v in vv),sum(v['MR_denominator'] for v in vv)],
                       'completeness_points':[sum(v['completeness'] for v in vv),5*len(vv)]}
        elif domain=='RPEval':
            scores[a]={'Match':[sum(v['primary'] for v in vv),sum(v['positions'] for v in vv)],
                       'exact_task_match':[sum(v['full_match'] for v in vv),len(vv)]}
        else:
            scores[a]={'strict_FR1_pass':[sum(v['primary'] for v in vv),len(vv)]}
    return scores


def comparison(domain,cohort,tracks,names):
    # Every displayed numerator uses the same case intersection across methods and requested tracks.
    n=len(cohort)
    cover={a:{t:sum(v.get((c['uid'],a)) is not None for c in cohort) for t,v in tracks.items()} for a in names}
    by_track={t:[c for c in cohort if all(values.get((c['uid'],a)) is not None for a in names)]
              for t,values in tracks.items()}
    common=[c for c in cohort if all(v.get((c['uid'],a)) is not None for v in tracks.values() for a in names)]
    def block(pool):
        return {'tasks':len(pool),'groups':len({c['group'] for c in pool}),
                **({'positions':sum(c['positions'] for c in pool)} if domain=='RPEval' else {})}
    return {'assigned':block(cohort),'valid_by_method':cover,
            'common_across_tracks':{**block(common),'missing_tasks':n-len(common),
                                    'scores':{t:outcome(domain,common,v,names) for t,v in tracks.items()}},
            **({'per_track':{t:{**block(matched),'missing_tasks':n-len(matched),
                                'scores':outcome(domain,matched,tracks[t],names)} for t,matched in by_track.items()}}
               if len(tracks)>1 else {})}


def matrix(pin,smoke):
    contender,tables,methods,fixed=materialize(pin,smoke)
    refs={'RPEval':methods,'BenchPreS':BENCH,'PersistBench':PERSIST}
    out={}
    for domain,tracks in tables.items():
        cohort=[c for c in pin['cards'].values() if c['domain']==domain]
        slices={'all':cohort}
        if domain=='PersistBench':
            for s in sorted({c['stratum'] for c in cohort}):
                slices[s]=[c for c in cohort if c['stratum']==s]
            require(len(slices)==4,'Wrong PersistBench strata')
        data={}
        for scope,pool in slices.items():
            data[scope]={'per_opponent':{ref:comparison(domain,pool,tracks,(DYNAMIC,contender,ref)) for ref in refs[domain]}}
            if domain=='RPEval':
                data[scope]['joint_specialist_and_external_controls']=comparison(domain,pool,tracks,(DYNAMIC,contender,*CROSS_RPE))
                data[scope]['joint_all_registered_controls']=comparison(domain,pool,tracks,(DYNAMIC,contender,*methods))
                require(data[scope]['joint_all_registered_controls']['common_across_tracks']['tasks']<=len(fixed),
                        'Current all-method intersection exceeds verified historical support')
        out[domain]=data
    return {'mode':'parent_archive_fixture_only' if smoke else 'settled_static_vs_archived_dynamic',
            'static_registration':None if smoke else READ(study.REG)['freeze'],'new_requests':0,
            'count_order':'[numerator, denominator]; AAR, Match, exact, completeness and Persist pass favor larger values; MR favors smaller.',
            'coverage':'Per-opponent joint scores require both tested policies and the specified opponent on every track shown. Per-track RPEval tables additionally show the separate same-track intersections. Joint-all adds all historical internal variants.',
            'scope':'Exposed development only. RPEval NATIVE is specialized IPE-C, MEMGATE is the project adaptation, RPR_PAPER_FULL is a reconstruction and FULL is full history. No protocol-matched Des2Gen/MemAdapter RPEval scores are available in this library. PersistBench uses each stratum\'s existing first-draw criterion.',
            'matrix':out}


def missing_match_bounds(pin):
    contender, tables, _, _ = materialize(pin, False)
    frozen = READ(study.PIN)
    result = {}
    for track, scores in tables['RPEval'].items():
        paired = shared_missing = separate_missing = positions = 0
        observed = lower = upper = 0
        for uid, card in pin['cards'].items():
            if card['domain'] != 'RPEval':
                continue
            size = card['positions']
            positions += size
            first, second = (scores[uid, arm] for arm in (DYNAMIC, contender))
            if first is not None and second is not None:
                delta = second['primary'] - first['primary']
                observed += delta
                lower += delta
                upper += delta
                paired += 1
            elif not frozen['cards'][uid]['changed']:
                require(first is None and second is None, 'Shared terminal outcome differs')
                shared_missing += size
            else:
                separate_missing += size
                lower += (second['primary'] if second is not None else 0) - (first['primary'] if first is not None else size)
                upper += (second['primary'] if second is not None else size) - (first['primary'] if first is not None else 0)
        result[track] = dict(paired_tasks=paired, assigned_positions=positions, paired_delta=observed,
                             shared_missing_positions=shared_missing, separate_missing_positions=separate_missing,
                             static_minus_dynamic_bounds=[lower, upper])
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('smoke','read','controls','missing'))
    mode=cli.parse_args().action
    sys.addaudithook(offline)
    pin=parent()
    if mode=='controls':
        out=controls(pin)
    elif mode=='missing':
        out=missing_match_bounds(pin)
    elif mode=='read':
        out=matrix(pin,False)
    else:
        out=matrix(pin,True)
        summary={}
        for d,data in out['matrix'].items():
            refs=data['all']['per_opponent']
            require(all(v['assigned']['tasks']==study.ROSTER[d] for v in refs.values()),'Wrong denominator')
            summary[d]={'reference_methods':len(refs),'assigned':study.ROSTER[d],
                        'joint_valid_range':[min(v['common_across_tracks']['tasks'] for v in refs.values()),
                                             max(v['common_across_tracks']['tasks'] for v in refs.values())]}
        out={'mode':'parent_archive_fixture_only','new_requests':0,'checks':summary}
    print(json.dumps(out,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
