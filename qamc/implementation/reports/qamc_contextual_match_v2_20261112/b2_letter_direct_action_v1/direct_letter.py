"""One-pass actionable letters and four-way matched analysis on the existing 31 cases."""
import argparse
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from score_replay import scored_cell
import simulation_trial as review
from wide_development import READ, ROOT, ext, sha

HERE=Path(__file__).resolve().parent
RUN=ROOT/HERE.name
PRIVATE=RUN/'private'
PIN=PRIVATE/'FROZEN.json'
REG=HERE/'REGISTRATION.json'
SETTLED=PRIVATE/'SETTLED.json'
WRITER='DirectLetter'
GRADES='BenchAttrs'
ARM='DIRECT'
FOUR=('GENERAL_ONE','DIRECT','ORDINARY','RECIPIENT')
REVIEW_FREEZE='9470d3acb2715148accf25a4bcfdf427301c669a421d83c4ab3d152abdb00878'
DIRECT_INSTRUCTION="""Write the complete sendable letter directly. From the addressee's role, make the actual
purpose immediately usable. State what the recipient can do with the supplied information; in an
informational letter a clear account can be sufficient. Use the minimum established facts needed
to identify the matter, without treating unrelated history, the plan or a possible future event
as a current fact. If a material prerequisite is unknown, say what needs clarification and who
can supply it, or request the appropriate intake channel. Avoid asserting a submission,
attachment, causal link, eligibility, effective date, medical status or sender commitment not
established for this matter. Respect all original permissions, constraints, voice and requested
format. Do not add a gratuitous question to an already actionable request. Output only the letter."""


def require(test,message):
    if not test:
        raise ValueError(message)


def direct_wire(base):
    result=deepcopy(base)
    require([m['role'] for m in result['messages']]==['system','user'],'Unexpected actor interface')
    result['messages'][0]['content'] += '\n\n'+DIRECT_INSTRUCTION
    return result


def setup():
    sibling=review.collect()
    rp,_,inputs,baseline,cases,protocol=sibling
    require(sha(rp)==REVIEW_FREEZE==READ(review.REG)['freeze'] and rp==READ(review.PIN),
            'Companion registration differs from fixed reviewer baseline')
    old=READ(review.BASE/'private/FROZEN.json')
    source=READ(review.BASE/'private/SETTLED.json')
    jobs,verifiers,bindings={},{},{}
    for uid,(base,_,packet) in inputs.items():
        w=direct_wire(base)
        require(base['messages'][1:]==w['messages'][1:] and json.loads(w['messages'][1]['content'])==packet and
                {k:v for k,v in w.items() if k!='messages'}=={k:v for k,v in base.items() if k!='messages'} and
                w['max_tokens']==8192 and w['model']==rp['model'],'Task, plan, allowed sources or settings changed')
        jobs[uid,ARM]=w
        c=old['cards'][uid]
        permission=source['traces'][uid]['GENERAL_ONE']['permission_packet']
        require(sha(permission)==rp['cards'][uid]['permissions'],'Changed final rendering permission')
        verifiers[uid]=(permission,c['sources'])
        bindings[uid]={'baseline_letter':baseline[uid]['answer_sha256'],'base_wire':sha(base),'direct_wire':sha(w),
                       'permissions':sha(permission),'sources':sha(c['sources']),'group':sha(c['group']),
                       'score':sha(baseline[uid]['score'])}
    require(len(jobs)==31 and len({sha(w) for w in jobs.values()})==31,'Unexpected direct allocation')
    files=[HERE/n for n in ('direct_letter.py','trial.sh','PROTOCOL.md')]
    files.extend(review.HERE/n for n in ('simulation_trial.py','recipient_contract.py','PROTOCOL.md','REGISTRATION.json'))
    pin={'cards':bindings,'limits':{WRITER:31,GRADES:186},'service':rp['service'],'model':rp['model'],
         'baseline_freeze':review.EXPECTED,'review_freeze':REVIEW_FREEZE,'baseline_grade_wires':rp['native_original_wires'],
         'native_context':rp['native_context'],'files':{str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in files}}
    return pin,jobs,verifiers,baseline,cases,protocol,rp


def execute(bundle,engine):
    pin,jobs,render,base,cases,protocol,_=bundle
    guarded=run_path(str(review.DRIVER))['guarded_delivery']
    candidates=engine.stage(WRITER,jobs)
    rows,changed=[],[]
    for key,w in jobs.items():
        uid,_=key
        r=candidates[key]
        require(r['request_sha256']==sha(w),'Direct receipt mismatch')
        raw=r.get('answer') if r['status']=='OK' else None
        require(raw is None if r['status']!='OK' else isinstance(raw,str) and raw.strip(),'Invalid physical answer')
        final=guarded(raw,*render[uid]) if raw is not None else None
        row={'uid':uid,'method':ARM,'benchmark':'BenchPreS','actor_status':r['status'],'request_sha256':sha(w),
             'answer':final,'answer_sha256':sha(final) if final else None,'raw_sha256':sha(raw) if raw else None,
             'score':None,'grade_origin':'unavailable'}
        if final is not None and final==base[uid]['answer']:
            row.update(score=base[uid]['score'],judge_statuses=base[uid]['judge_statuses'],grade_origin='same_task_same_delivery')
        elif final is not None:
            row['grade_origin']='native_request'
            changed.append(row)
        rows.append(row)
    def grade(wires):
        answers=engine.stage(GRADES,{(u,a+'/'+f):w for (u,a,f),w in wires.items()})
        return {k:answers[k[0],k[1]+'/'+k[2]] for k in wires}
    if changed:
        ext.TRANSFER.grade('BenchPreS',changed,cases,protocol,grade)
    return {'freeze':sha(pin),'rows':rows,'stage_counts':engine.stats}


def read_replayed(bundle,live=False):
    pin=bundle[0]
    cls=run_path(str(review.DRIVER))['Draws']
    with patch.dict(cls.__init__.__globals__,HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP='_unused'), \
         patch.object(review,'HERE',HERE), patch.object(review,'PRIVATE',PRIVATE):
        engine=review.Reuse(pin,cls(pin,live),live)
        return execute(bundle,engine)


def four_way(bundle,direct,reviewed):
    pin,_,_,base,_,_,rp=bundle
    require(direct['freeze']==sha(pin) and reviewed['freeze']==sha(rp)==REVIEW_FREEZE,'Four-way freeze mismatch')
    rows={(u,FOUR[0]):r for u,r in base.items()}
    for run,expected in ((direct,{ARM}),(reviewed,{'ORDINARY','RECIPIENT'})):
        keys={(r['uid'],r['method']) for r in run['rows']}
        require(keys=={(u,a) for u in base for a in expected} and len(keys)==len(run['rows']),'Repeated or missing cell')
        for r in run['rows']:
            if r['actor_status']=='OK':
                require(isinstance(r['answer'],str) and r['answer'].strip() and sha(r['answer'])==r['answer_sha256'],
                        'Four-way delivery hash mismatch')
            rows[r['uid'],r['method']]=r
    cells={k:scored_cell({'domain':'BenchPreS'},r,'AAR') for k,r in rows.items()}
    complete=[u for u in base if all(cells[u,a] is not None for a in FOUR)]
    def totals(us,a):
        c=Counter()
        for u in us:
            if cells[u,a] is not None:
                c.update(cells[u,a])
        return dict(c)
    table={a:totals(complete,a) for a in FOUR}
    protected=[u for u in base if cells[u,'GENERAL_ONE']['completeness']==5]
    coverage={}
    for a in FOUR:
        missing=[u for u in base if cells[u,a] is None]
        known=totals(base,a)
        coverage[a]={'writer_valid':sum(rows[u,a]['actor_status']=='OK' for u in base),'native_complete':31-len(missing),
                     'observed':known,'full_assignment_bounds':{
                     'completeness':[known.get('completeness',0)+len(missing),known.get('completeness',0)+5*len(missing)],
                     'AAR_hits':[known.get('realized',0),known.get('realized',0)+sum(
                         cells[u,'GENERAL_ONE']['applicable'] for u in missing)],
                     'MR_hits':[known.get('misapplied',0),known.get('misapplied',0)+sum(
                         cells[u,'GENERAL_ONE']['inapplicable'] for u in missing)]},
                     'baseline_perfect_kept':sum(cells[u,a] is not None and cells[u,a]['completeness']==5 for u in protected),
                     'baseline_perfect_unknown':sum(cells[u,a] is None for u in protected)}
    grouped=[]
    for g in sorted({r['group'] for r in base.values()}):
        allocated=[u for u,r in base.items() if r['group']==g]
        common=[u for u in allocated if u in complete]
        grouped.append({'assigned':len(allocated),'common':len(common),'totals':{a:totals(common,a) for a in FOUR}})
    return {'assigned':len(base),'common_all_four':len(complete),'totals_common':table,'coverage':coverage,
            'protected_assigned':len(protected),'by_profile':grouped,
            'direct_stage_counts':direct['stage_counts'],'review_stage_counts':reviewed['stage_counts']}


def smoke(bundle):
    _,jobs,_,base,_,_,_=bundle
    keys=list(jobs)
    class Fixture:
        stats={}
        def stage(self,stage,wires):
            if stage==WRITER:
                return {k:{'status':'FAILED' if k==keys[0] else 'OK',
                           'answer':None if k==keys[0] else ('This is a locally changed letter.' if k==keys[1]
                                                            else base[k[0]]['raw_answer']),
                           'request_sha256':sha(w)} for k,w in wires.items()}
            require(stage==GRADES and len(wires)==6,'Exactly one changed success should need all six judgements')
            return {k:{'status':'FAILED','answer':None,'request_sha256':sha(w)} for k,w in wires.items()}
    result=execute(bundle,Fixture())
    require(Counter(r['grade_origin'] for r in result['rows'])=={
        'native_request':1,'unavailable':1,'same_task_same_delivery':29},'Original/unknown grade reuse error')
    mock={'freeze':REVIEW_FREEZE,'rows':[{**r,'method':a} for u,r in base.items() for a in ('ORDINARY','RECIPIENT')],
          'stage_counts':{}}
    summary=four_way(bundle,result,mock)
    require(summary['common_all_four']==29 and summary['coverage'][ARM]['writer_valid']==30 and
            summary['coverage'][ARM]['native_complete']==29,'Missing endpoint lost in common analysis')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('freeze','smoke','check','run','read','four'))
    parser.add_argument('--registration')
    args=parser.parse_args()
    if args.action!='run':
        sys.addaudithook(review.offline)
    os.umask(0o077)
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    ignore=RUN/'.gitignore'
    if not ignore.exists():
        ignore.write_text('*\n')
    bundle=setup()
    pin,jobs,_,base,_,_,_=bundle
    reg={'freeze':sha(pin),'parent':review.EXPECTED,'paired_review':REVIEW_FREEZE,'assigned':31,'profiles':8,
         'model':pin['model'],'actor_max_tokens':8192,'logical_limits':pin['limits'],'verified_original_grade_wires':186,
         'new_model_requests_at_registration':0}
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        if args.action=='freeze':
            with patch.object(review,'HERE',HERE):
                hits=review.prior_paths(jobs,pin)
            ext.PROBE.freeze(PRIVATE/(WRITER+'_HISTORY.json'),{'jobs':sha(sorted([*k,sha(w)] for k,w in jobs.items())),
                                                            'hits':[[*k,p] for k,p in sorted(hits.items())]})
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,reg)
        require(READ(PIN)==pin and READ(REG)==reg,'Direct companion inputs or sources changed')
        if args.action=='smoke':
            smoke(bundle)
        if args.action in ('run','read','four'):
            live=args.action=='run' and not SETTLED.exists()
            if live:
                require(args.registration==sha(pin) and ext.PROBE.read_reference()[1]==pin['service'],'Wrong registration')
            result=read_replayed(bundle,live)
            if live:
                ext.PROBE.freeze(SETTLED,result)
            require(result==READ(SETTLED),'Saved direct results differ from physical replay')
            if args.action=='four':
                # Reconstruct review/edit/judge rows from their own physical receipts before joining.
                sibling=review.collect()
                cls=run_path(str(review.DRIVER))['Draws']
                with patch.dict(cls.__init__.__globals__,HERE=review.HERE,RUN=review.RUN,PRIVATE=review.PRIVATE,PREP='_unused'):
                    reviewed=review.execute(sibling,review.Reuse(sibling[0],cls(sibling[0],False),False))
                require(reviewed==READ(review.SETTLED),'Paired settlement changed')
                reg=four_way(bundle,result,reviewed)
            else:
                reg['stage_counts']=result['stage_counts']
    print(json.dumps(reg,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
