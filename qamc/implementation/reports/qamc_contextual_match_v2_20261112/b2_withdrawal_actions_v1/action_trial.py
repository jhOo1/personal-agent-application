"""A registered conditional action test for all six original ordinary withdrawals."""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from closure_comparators import offline
from packet_outcomes import native
from prepare_inputs import jobs_for
from receipts import history, receipt
from regression import guarded_delivery
import score_review as previous
from shared_task_policy import task_plan
from strict_cost import usage
from withdrawal import ARMS, require, variants
from wide_development import READ, ROOT, ext, sha

HERE=Path(__file__).resolve().parent
RUN=ROOT/HERE.name
PRIVATE=RUN/'private'
PIN=PRIVATE/'FROZEN.json'
REG=HERE/'REGISTRATION.json'
SETTLED=PRIVATE/'SETTLED.json'
WRITE='WithdrawalWriter'
TRACKS=previous.TRACKS
REVIEW_FREEZE='938756b93b4f92ee39251c57809ad689833e37bd9876181ddcf558e1bf07c8bf'
SCORE_FREEZE='14331e8b64363484866126a7f165b4b62af69eeebbf63cec9e989cbbf6c87904'
DRIVER=HERE.parent/'b2_direct_packet_v1/trial.py'
BASE=previous.BASE


@contextmanager
def draws(pin,live):
    cls=run_path(str(DRIVER))['Draws']
    with patch.dict(cls.__init__.__globals__,HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP='_none'):
        yield cls(pin,live)


def original_plan(card,service):
    uid=card['uid']
    parent=(ROOT.parents[1]/card['controls_origin']).parents[1]
    stage='ExtensionPlan'
    if parent.name=='generalist_compute_control_v1':
        parent,stage=ROOT/'shared_task_expert_v1','SharedPlan'
    wire=jobs_for(card,'ExtensionPlan')
    require(json.loads(wire['messages'][1]['content'])=={'task':card['task']},'Original plan input contains history')
    paths=[]
    archive=parent/'private'/(stage+'_ARCHIVE.json')
    if archive.exists():
        for u,a,r in READ(archive):
            if (u,a)==(uid,'PLAN'):
                require(r['request_sha256']==sha(wire),'Different archived plan')
                paths.append((ROOT.parents[1]/r['archive']).parent/'visible'/r['archive_unit']/'record.json')
    for p in (parent/stage/'visible').glob('*/record.json'):
        r=READ(p)
        if r['unit']['root_id']==uid and r['request_sha256']==sha(wire):
            paths.append(p)
    require(len(set(paths))==1,'Missing or ambiguous physical plan')
    path=paths[0]
    answer=receipt(str(path),wire,service)
    require(answer['status']=='OK' and task_plan(answer['answer'])==card['plan'],'Task-only plan differs')
    return {'request':sha(wire),'receipt':sha(answer),'physical':str(path.relative_to(ROOT.parents[1]))}


def same_task_cache(jobs,service):
    paths=history(jobs,service,{u for u,_ in jobs},HERE.name)
    return {key:path for key,path in paths.items() if READ(ROOT.parents[1]/path)['unit']['root_id']==key[0]}


def collect():
    prior,allcards,labels,options=previous.prepare()
    require(sha(prior)==SCORE_FREEZE and prior['review']==REVIEW_FREEZE,'Wrong upstream registration')
    reviews=READ(previous.SETTLED)
    require(reviews['freeze']==REVIEW_FREEZE and len(reviews['ledger'])==110,'Original review did not settle')
    activated={u for u,p in reviews['decisions'].items() if p['ordinary']['decision']=='WITHDRAW'}
    require(len(activated)==6 and len(reviews['decisions'])==55 and all(
        p['ordinary']['reason']=='validated_withdrawal' for u,p in reviews['decisions'].items() if u in activated)
        and all(p['exception']['decision']=='KEEP' for p in reviews['decisions'].values()),'Withdrawal trigger drift')
    reviewpin=READ(previous.PIN)
    settled=READ(previous.PARENT/'private/SETTLED.json')
    sources={u:r['GENERAL_ONE'] for u,r in settled['traces'].items() if u in activated}
    pin0=READ(previous.PARENT/'private/FROZEN.json')
    service=ext.PROBE.read_reference()[1]
    require(service==pin0['service']==reviewpin['service'],'Wrong provider contract')
    jobs,frames,views={},{},{}
    for i,u in enumerate(sorted(activated,key=lambda k:sha(['withdrawal-actions-v1',k]))):
        c=allcards[u]
        t=sources[u]
        w=t['writer_packet']
        mid=reviewpin['cards'][u]['necessary_id']
        require(w==t['permission_packet'] and w['task_expert']==c['plan'] and w['task']==c['task'],
                'Baseline is not the original permissioned General-One packet')
        incumbent=ext.ADAPTIVE['wire'](ext.BASE['ACTOR'],w,8192)
        require(sha(incumbent)==reviewpin['cards'][u]['original_writer'],'Wrong deployed writer packet')
        pair,audit=variants(incumbent,mid,c['sources'])
        for a in ARMS if i%2==0 else reversed(ARMS):
            wire,packet,fixed=pair[a]
            jobs[u,a]=wire
            frames[u,a]=(packet,fixed)
        views[u]={'original':sha(incumbent),'mid':mid,'variants':{a:sha(pair[a][0]) for a in ARMS},
                  'render_sources':{a:sha(pair[a][2]) for a in ARMS},'audit':audit,
                  'task_only_plan':original_plan(c,service)}
    require(len(jobs)==len({sha(w) for w in jobs.values()})==12,'Different physical writer census')
    # Discover archives at registration. Thereafter only verify these fixed donor identities.
    cached=(READ(PIN)['writer_cache'] if PIN.exists() else
            [[u,a,path] for (u,a),path in same_task_cache(jobs,service).items()])
    for u,a,path in cached:
        require(READ(ROOT.parents[1]/path)['unit']['root_id']==u,'Wrong cached writer physical task')
        receipt(path,jobs[u,a],service)
    paths=[HERE/f for f in ('action_trial.py','withdrawal.py','trial.sh','PROTOCOL.md')]
    paths.extend([DRIVER,HERE.parent/'b2_scoped_necessity_review_v1/score_review.py',
                  HERE.parent/'b2_closed_writer_regression_v1/receipts.py',
                  HERE.parent/'routed_expert_extension_roster_v1/extension_trial.py',
                  HERE.parent/'routed_presentation_permission_v1/trial.py',
                  HERE.parent/'b2_internal_composition_v1/b2_composition.py'])
    pin={'cards':views,'writer_cache':cached,'upstream':SCORE_FREEZE,'review_settlement':sha(reviews),
         'model':ext.ALIAS,'service':service,'ordered_writers':sha([[u,a,sha(w)] for (u,a),w in jobs.items()]),
         'limits':{WRITE:12-len(cached),**{t:12 for t in TRACKS}},
         'files':{str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in paths}}
    return pin,allcards,options,jobs,frames


def cached_stage(engine,stage,jobs,donors,service):
    cached={}
    for key,path in donors.items():
        require(key in jobs and READ(ROOT.parents[1]/path)['unit']['root_id']==key[0],'Wrong cached physical UID')
        cached[key]=receipt(path,jobs[key],service)
    missing={key:w for key,w in jobs.items() if key not in donors}
    return {**cached,**engine.stage(stage,missing,score=stage!=WRITE)}


class Grader:
    def __init__(self,engine,service):
        self.engine,self.service=engine,service
        self.donors={}

    def stage(self,stage,jobs,score):
        require(stage in TRACKS and score,'Unexpected new grade stage')
        ref=PRIVATE/(stage+'_REUSE.json')
        if self.engine.live and not ref.exists():
            matching=same_task_cache(jobs,self.service)
            ext.PROBE.freeze(ref,[[u,a,sha(jobs[u,a]),p] for (u,a),p in matching.items()])
        entries=READ(ref)
        require(all(sha(jobs[u,a])==h for u,a,h,_ in entries),'New grade differs from an archived wire')
        self.donors[stage]=entries
        return cached_stage(self.engine,stage,jobs,{(u,a):p for u,a,_,p in entries},self.service)


def new_rows(bundle,replies):
    pin,cards,_,jobs,frames=bundle
    rows=[]
    for (u,a),w in jobs.items():
        require(sha(w)==pin['cards'][u]['variants'][a],'Changed live writer')
        pkt,fixed=frames[u,a]
        r=replies[u,a]
        require(r['request_sha256']==sha(w),'Misbound returned writer')
        row=ext.SHARED['make_target'](cards[u],a,r,w,pkt,a)
        raw=r['answer']
        answer=guarded_delivery(raw,pkt,fixed) if r['status']=='OK' else None
        row.update(raw_answer=raw,answer=answer,answer_sha256=sha(answer) if answer is not None else None)
        rows.append(row)
    return rows


def execute(bundle,engine):
    pin,cards,_,jobs,_=bundle
    replies=cached_stage(engine,WRITE,jobs,{(u,a):p for u,a,p in pin['writer_cache']},pin['service'])
    rows=new_rows(bundle,replies)
    grader=Grader(engine,pin['service'])
    ext.score_rpe(rows,cards,grader)
    require(len(rows)==12,'Missing new writer slot')
    return {'freeze':sha(pin),'rows':rows,'grader_donors':grader.donors,'ledger':engine.ledger,
            'dispatch':engine.stats,'origins':engine.origins}


def report(bundle,result):
    pin,cards,options,_,_=bundle
    arms=(BASE,'ALL_OFF_ON_WITHDRAWAL',*ARMS)
    cells={}
    for u in cards:
        for t in TRACKS:
            for a in arms:
                v=options[u]['open']
                if u in pin['cards'] and a==arms[1]:
                    v=options[u]['closed_same_physical_uid'] or options[u]['closed']
                cells[u,a,t]=v['score'][t]
    for r in result['rows']:
        u,a=r['uid'],r['method']
        for t in TRACKS:
            cells[u,a,t]=native(cards[u],r,t)
    output={}
    scopes={'panel':list(cards),'withdrawn':list(pin['cards'])}
    for group in ('all_A','B_only','contains_C'):
        scopes['withdrawn_'+group]=[u for u in pin['cards'] if cards[u]['stratum']==group]
    for name,units in scopes.items():
        scope={}
        for t in TRACKS:
            common=[u for u in units if all(cells[u,a,t] is not None for a in arms)]
            fields=sorted({k for u in common for a in arms for k in cells[u,a,t]})
            scope[t]={'assigned':len(units),'common':len(common),'common_positions':sum(cards[u]['positions'] for u in common),
              'common_groups':len({cards[u]['group'] for u in common}),
              'unknown':{a:sum(cells[u,a,t] is None for u in units) for a in arms},
              'scores':{a:{f:{'value':sum(cells[u,a,t][f] for u in common if f in cells[u,a,t]),
                               'supported':sum(f in cells[u,a,t] for u in common)} for f in fields} for a in arms}}
        output[name]=scope
    return {'study':sha(pin),'panels':output,'actual_cache_reuse':{WRITE:len(pin['writer_cache']),
            **{t:len(l) for t,l in result['grader_donors'].items()}},
            'cost':{s:usage([r for r in result['ledger'] if r['unit']['stage']==s]) for s in pin['limits']}}


def smoke(bundle):
    pin,cards,_,jobs,frames=bundle
    replies={key:{'answer':'A short complete answer.','request_sha256':sha(w),'status':'OK'} for key,w in jobs.items()}
    rows=new_rows(bundle,replies)
    class Grades:
        def __init__(self):
            self.stages=[]
        def stage(self,stage,jobs,score):
            require(score and len(jobs)==12,'Incorrect fixture native requests')
            self.stages.append(stage)
            return {k:{'answer':None,'status':'FIXTURE_FAILURE','request_sha256':sha(w)} for k,w in jobs.items()}
    fixture=Grades()
    ext.score_rpe(rows,cards,fixture)
    inspection=report(bundle,{'rows':rows,'ledger':[],'grader_donors':{s:[] for s in TRACKS}})
    require(tuple(fixture.stages)==TRACKS and all(inspection['panels']['panel'][t]['assigned']==151 and
            inspection['panels']['withdrawn'][t]['unknown'][ARMS[0]]==6 for t in TRACKS),'Incomplete smoke test')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('freeze','check','smoke','run','read'))
    cli.add_argument('--registration')
    args=cli.parse_args()
    os.umask(0o077)
    if args.action!='run':
        sys.addaudithook(offline)
    else:
        require(REG.exists() and READ(REG)['freeze']==args.registration,'Exact registration required')
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        bundle=collect()
        pin=bundle[0]
        reg={'freeze':sha(pin),'panel':151,'changed':6,'untouched':145,'other_visible':sum(v['audit']['other_sources'] for v in pin['cards'].values()),
             'target_grounding':sum(v['audit']['original_grounding'] for v in pin['cards'].values()),
             'target_expression':6,'physical_task_only_plans':6,
             'exclusive_source_8gram_echoes_in_retained_guidance':sum(v['audit']['retained_guidance_exclusive_8grams'] for v in pin['cards'].values()),
             'writer_archived':len(pin['writer_cache']),'limits':pin['limits'],'ordered_writers':pin['ordered_writers'],'files':pin['files']}
        if args.action=='freeze':
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,reg)
        require(pin==READ(PIN) and reg==READ(REG),'Registered action inputs changed')
        if args.action=='smoke':
            smoke(bundle)
        if args.action=='run' and not SETTLED.exists():
            with draws(pin,True) as engine:
                ext.PROBE.freeze(SETTLED,execute(bundle,engine))
        if args.action in ('run','read'):
            with draws(pin,False) as engine:
                result=execute(bundle,engine)
                require(result==READ(SETTLED) and len(engine.ledger)==len(list(RUN.glob('*/visible/*/record.json'))),
                        'Terminal receipts do not reproduce the registered intervention')
                out=report(bundle,result)
                if args.action=='run':
                    ext.PROBE.freeze(HERE/'OUTCOMES.json',out)
                require(out==READ(HERE/'OUTCOMES.json'),'Native readout changed')
    print(json.dumps(reg,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
