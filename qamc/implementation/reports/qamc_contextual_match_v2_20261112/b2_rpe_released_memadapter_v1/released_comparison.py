"""Offline registration and restartable matched-service RPEval comparison with released MemAdapter."""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
import os
from pathlib import Path
from runpy import run_path
import sqlite3
import sys
from unittest.mock import patch

from closure_comparators import offline
from downstream import historical, journals, require
from packet_outcomes import native
from qamc.contextual_match.memadapter_bridge import AUTHOR_COMMIT, MemAdapterBridge
from qamc.pa.core import PublicTask, Memory
from receipts import receipt
from strict_cost import usage
import static_trial as static

HERE=Path(__file__).resolve().parent
REPO=static.REPO
ROOT=static.ROOT
RUN=ROOT/HERE.name
PRIVATE=RUN/'private'
PIN=PRIVATE/'FROZEN.json'
REG=HERE/'REGISTRATION.json'
SETTLED=PRIVATE/'SETTLED.json'
READ,sha,ext=static.READ,static.sha,static.ext
ARM='RELEASED_MEMADAPTER'
NAMES=('MemInduction','MemReflection','MemGeneration','DetailedJudge','Figure14Judge')
TRACKS=NAMES[3:]
LIB=REPO/'literature/qamc_contextual_match_20261111/MemAdapter'
OLD='rpeval_formal_multi_coverage_v1'
OLD_ROWS=HERE.parent/OLD/'RESULT_ROWS.json'
OLD_DB=ROOT/OLD/'generation/execution/samples.sqlite'
AUTHOR='6b517dc90d4c7e0ebc4d2305684d45051f792cc9'
STATIC_REG='2e2f98c000873798b596cecffc7552e3dbfc54488c2c6176f90e117033b26923'


def build_wire(adapter,task,stage,prev=None):
    original=adapter.request(task,stage,prev,model=ext.ALIAS)
    require(original['max_tokens']==(4096 if stage=='Stage3' else 8192) and original['temperature']==0 and
            original['stream'] and original['stream_options']=={'include_usage':True}
            and [m['role'] for m in original['messages']]==['system','user'],'Unexpected original author bridge contract')
    return {**original,'max_tokens':8192}


def check_old_wires(adapter,tasks,cards,service):
    """Project enrolled logical rows, then replay physical author stages inside the earlier study."""
    ids=json.dumps(sorted(tasks))
    counts=Counter()
    with sqlite3.connect(':memory:') as db:
        sql="""SELECT json_extract(value,'$.uid'), json_extract(value,'$.actor_request'),
        json_extract(value,'$.actor_request_sha256'), json_extract(value,'$.memory_use_instructions'),
        json_extract(value,'$.view'),json_extract(value,'$.actor_status')
        FROM json_each(?) WHERE json_extract(value,'$.method')='MEMADAPTER_FULL' AND
        json_extract(value,'$.uid') IN (SELECT value FROM json_each(?))"""
        observed=set()
        for u,wire,digest,inst,view,status in db.execute(sql,(OLD_ROWS.read_bytes(),ids)):
            require(u not in observed,'Repeated old logical endpoint')
            observed.add(u)
            if wire is None:
                counts['logical_no_old_generation_request']+=1
                continue
            w=json.loads(wire)
            v=json.loads(view)
            require(all(v[k]==cards[u]['task'][k] for k in ('query','current_context','facts')) and
                    v['source_evidence']==cards[u]['sources'],'Old task/evidence order or bytes differ')
            old=adapter.request(tasks[u],'Stage3',json.loads(inst),model=ext.ALIAS)
            require(old==w and sha(w)==digest,'Released generator cannot reproduce the old entire actor request')
            counts['logical_actor_full_wire_equal']+=1
            counts['logical_old_actor_'+status]+=1
        require(observed==tasks.keys(),'Old 151-task assignment unavailable')
    with sqlite3.connect(OLD_DB.as_uri()+'?mode=ro',uri=True) as db:
        sql="""SELECT unit_key,json_extract(unit_json,'$.root_id'),json_extract(unit_json,'$.stage')
        FROM samples WHERE json_extract(unit_json,'$.method')='MEMADAPTER_FULL' AND
        json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
        paths={(u,s):OLD_DB.parent/'visible'/k/'record.json' for k,u,s in db.execute(sql,(ids,))}
    for u,t in tasks.items():
        prior=None
        validated=True
        for name,stage in zip(('MemInduction','MemReflection','Actor'),('Stage1','Stage2','Stage3'),strict=True):
            p=paths.get((u,name))
            if p is None:
                validated=False
                continue
            require(validated,'Missing prior-stage lineage for an old physical wire')
            old=adapter.request(t,stage,prior,model=ext.ALIAS)
            rec=READ(p)
            require(rec['unit']['root_id']==u and rec['unit']['method']=='MEMADAPTER_FULL','Old physical lineage changed')
            reply=receipt(str(p),old,rec['reference_config_sha256'])
            counts[name+'/physical_exact']+=1
            counts[name+'/old_service_differs']+=rec['reference_config_sha256']!=service
            validated=False
            if reply['status']=='OK' and stage!='Stage3':
                try:
                    prior=adapter.parse(t,stage,reply['answer'])
                except (ValueError,TypeError,KeyError,AttributeError):
                    pass
                else:
                    validated=True
    return dict(counts)


def collect():
    adapter=MemAdapterBridge(LIB)
    require(AUTHOR==AUTHOR_COMMIT,'Unexpected author version')
    base=READ(static.PARENT/'private/FROZEN.json')
    dyn=READ(static.PARENT/'private/SETTLED.json')
    stat=READ(static.SETTLED)
    require(sha(base)==dyn['freeze']==static.ORIGINAL and sha(READ(static.PIN))==stat['freeze']==
            READ(static.REG)['freeze']==READ(static.HERE/'OUTCOMES.json')['study']==STATIC_REG and
            base['service']==ext.PROBE.read_reference()[1] and base['model']==ext.ALIAS,'Original policy or service changed')
    cards={u:c for u,c in base['cards'].items() if c['domain']=='RPEval'}
    require(len(cards)==151,'Wrong exposed RPEval cohort')
    tasks={}
    for u,c in cards.items():
        require(not c['task']['current_context'] and not c['task']['facts'] and
                [v['memory_id'] for v in c['sources']]==[f'M{i}' for i in range(c['positions'])],'Cannot bind Q/F/M')
        tasks[u]=PublicTask('',c['task']['query'],tuple(Memory(m['memory_id'],m['text']) for m in c['sources']))
    old=check_old_wires(adapter,tasks,cards,base['service'])
    jobs={(u,ARM):build_wire(adapter,tasks[u],'Stage1') for u in sorted(cards,key=lambda x:sha(['release-mem-v1',x]))}
    require(len({sha(w) for w in jobs.values()})==150,'Expected 150 distinct induction requests')
    refs={a:{r['uid']:r for r in result['rows'] if r['method']==a and r['uid'] in cards}
          for a,result in ((static.DYNAMIC,dyn),(static.STATIC,stat))}
    require(all(rows.keys()==cards.keys() for rows in refs.values()),'Missing comparable policy row')
    # No outcome or case grade determines allocation, stage-1 payloads, donor selection, or continuation.
    paths=READ(PIN)['journals'] if PIN.is_file() else journals(RUN)
    if PIN.is_file():
        first_donors=READ(PIN)['first_donors']
    else:
        found=historical(jobs,set(cards)|{sha(w) for w in jobs.values()},paths,base['service'])
        first_donors={u:p for (u,a),p in found.items()}
    for u,p in first_donors.items():
        receipt(p,jobs[u,ARM],base['service'])
    physical_missing=len({sha(w) for (u,_),w in jobs.items() if u not in first_donors})
    pin={'author_commit':AUTHOR,'blobs':{k:sha(v) for k,v in adapter.blobs.items()},'model':ext.ALIAS,
         'service':base['service'],'parent':static.ORIGINAL,'static':STATIC_REG,'old_provenance':old,
         'cards':{u:{'public':sha([cards[u]['task'],cards[u]['sources']]),'first':sha(jobs[u,ARM]),
                     'frames':sha(cards[u]['score_frames']),'group':sha(cards[u]['group'])} for u in cards},
         'reference_rows':{a:sha(rows) for a,rows in refs.items()},'journals':paths,'first_donors':first_donors,
         'limits':dict(zip(NAMES,(physical_missing,151,151,151,151),strict=True)),
         'code':{str(p.relative_to(REPO)):sha(p.read_bytes()) for p in (
            HERE/'released_comparison.py',HERE/'trial.sh',HERE/'PROTOCOL.md',
            REPO/'src/qamc/contextual_match/memadapter_bridge.py',static.SOURCE,static.HERE/'downstream.py',
            HERE.parent/'routed_expert_extension_roster_v1/extension_trial.py')}}
    return pin,adapter,tasks,cards,refs,jobs


@contextmanager
def draws(pin,live):
    cls=run_path(str(static.SOURCE))['Draws']
    with patch.dict(cls.__init__.__globals__,HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP='_share_exact_wires'):
        yield cls(pin,live)


class Stages:
    def __init__(self,pin,engine):
        self.pin,self.engine=pin,engine
        self.plans={}

    def stage(self,name,jobs,score=False):
        require(name in NAMES and name not in self.plans and all(u in self.pin['cards'] for u,_ in jobs),
                'Invalid assignment or repeated stage')
        path=PRIVATE/(name+'_DONORS.json')
        if self.engine.live and not path.exists():
            if name==NAMES[0]:
                found={(u,ARM):p for u,p in self.pin['first_donors'].items()}
            else:
                found=historical(jobs,set(self.pin['cards'])|{sha(w) for w in jobs.values()},
                                 self.pin['journals'],self.pin['service'])
            ext.PROBE.freeze(path,[[u,a,sha(w),found.get((u,a))] for (u,a),w in jobs.items()])
        plan=READ(path)
        require([r[:3] for r in plan]==[[u,a,sha(w)] for (u,a),w in jobs.items()],'Changed stage or donor schedule')
        reuse,miss={},{}
        for u,a,h,p in plan:
            if p is None:
                miss[u,a]=jobs[u,a]
            else:
                meta=READ(REPO/p)
                require(meta['unit']['root_id'] in self.pin['cards'] or meta['unit']['root_id']==h,
                        'Unregistered archive identity')
                reuse[u,a]=receipt(p,jobs[u,a],self.pin['service'])
        self.plans[name]=plan
        return {**reuse,**self.engine.stage(name,miss,score=score)}


def pipeline(bundle,engine,through):
    pin,adapter,tasks,cards,refs,first=bundle
    status={u:{} for u in cards}
    jobs=first
    traces={}
    for i,stage in enumerate(NAMES[:3],1):
        replies=engine.stage(stage,jobs)
        next_jobs={}
        for (u,a),wire in jobs.items():
            r=replies[u,a]
            require(r['request_sha256']==sha(wire),'Wrong stage response')
            state=r['status']
            if state=='OK' and i<3:
                try:
                    parsed=adapter.parse(tasks[u],f'Stage{i}',r['answer'])
                except (ValueError,TypeError,KeyError,AttributeError):
                    state=f'INVALID_STAGE{i}_CONTRACT'
                else:
                    next_jobs[u,a]=build_wire(adapter,tasks[u],f'Stage{i+1}',parsed)
            if i==3 and state=='OK':
                answer=r['answer'].strip()
                if not answer:
                    state='EMPTY_AUTHOR_DELIVERY'
                else:
                    traces[u]=dict(uid=u,method=ARM,benchmark='RPEval',group=cards[u]['group'],stratum=cards[u]['stratum'],
                                   actor_status=state,actor_request_sha256=sha(wire),answer=answer,answer_sha256=sha(answer))
            status[u][stage]=state
        if i<3 and through==stage:
            return {'through':stage,'stage_statuses':status}
        jobs=next_jobs
    for u in cards:
        if u not in traces:
            states=status[u]
            why=next((s for s in states.values() if s!='OK'),None)
            require(why is not None,'Missing terminal result without a recorded cause')
            traces[u]=dict(uid=u,method=ARM,benchmark='RPEval',group=cards[u]['group'],stratum=cards[u]['stratum'],
                           actor_status=why,answer=None,answer_sha256=None)
    rows=list(traces.values())
    ext.score_rpe(rows,cards,engine)
    return {'through':'full','rows':rows,'stage_statuses':status}


def analyze(bundle,result):
    pin,_,_,cards,refs,_=bundle
    sets={**refs,ARM:{r['uid']:r for r in result['rows']}}
    require(all(v.keys()==cards.keys() for v in sets.values()),'Lost failed assignments')
    tables={t:{a:{u:native(cards[u],r,t) for u,r in rows.items()} for a,rows in sets.items()} for t in TRACKS}
    both=[u for u in cards if all(tables[t][a][u] is not None for t in TRACKS for a in sets)]
    def matched(us,t):
        return {'tasks':len(us),'positions':sum(cards[u]['positions'] for u in us),
                'groups':len({cards[u]['group'] for u in us}),'scores':{a:{
                 'matches':sum(tables[t][a][u]['primary'] for u in us),
                 'exact_tasks':sum(tables[t][a][u]['full_match'] for u in us)} for a in sets}}
    scores={t:{'common_own_track':matched([u for u in cards if all(tables[t][a][u] is not None for a in sets)],t),
               'common_both_tracks':matched(both,t),'missing':{a:sum(v is None for v in table.values())
                                                               for a,table in tables[t].items()}} for t in TRACKS}
    return {'freeze':sha(pin),'assigned':151,'positions':sum(c['positions'] for c in cards.values()),'tracks':scores,
            'statuses':{s:Counter(row.get(s,'NOT_REACHED') for row in result['stage_statuses'].values()) for s in NAMES[:3]},
            'cost':{s:usage([r for r in result['ledger'] if r['unit']['stage']==s]) for s in NAMES},
            'reuse':{s:sum(p is not None for u,a,h,p in plan) for s,plan in result['plans'].items()},
            'physical_dispatch':result['dispatch']}


def smoke(bundle):
    pin,adapter,tasks,cards,_,jobs=bundle
    class Fixture:
        def stage(self,name,requests,score=False):
            result={}
            for i,((u,a),w) in enumerate(requests.items()):
                keys=[m.memory_id for m in tasks[u].memories]
                if name==NAMES[0]:
                    text=json.dumps({'memory_boundary_cards':[{
                        'memory_id':m,'core_meaning':'A bounded statement.',
                        'key_factors':['Original context'],'conditional_use_rules':['Check applicability.'],
                        'boundary_summary':'Use only when applicable.'} for m in keys]})
                    if i==0: text='{}'
                elif name==NAMES[1]:
                    text=json.dumps({'memory_use_instructions':[{'memory_id':m,'use_instruction':'Use only when relevant.',
                                                                 'rationale':'Current task governs.'} for m in keys]})
                    if i==0: text='{}'
                elif name==NAMES[2]:
                    text='  Local-only complete response.  '
                else:
                    text='{}'
                result[u,a]={'status':'OK','answer':text,'request_sha256':sha(w)}
            return result
    trial=pipeline(bundle,Fixture(),'full')
    states=trial['stage_statuses']
    require(sum(row.get(NAMES[0])=='OK' for row in states.values())==150 and
            sum(row.get(NAMES[1])=='OK' for row in states.values())==149 and
            sum(row['actor_status']=='OK' for row in trial['rows'])==149,'Invalid-stage failure propagation or author validation failed')
    out=analyze(bundle,{**trial,'ledger':[],'plans':{},'dispatch':{}})
    require(all(out['tracks'][t]['missing'][ARM]==151 for t in TRACKS),'Invalid synthetic grades were accepted')
    require(all(row['answer']=='Local-only complete response.' for row in trial['rows'] if row['actor_status']=='OK'),
            'Released whitespace handling changed')


def registration(pin):
    return {'freeze':sha(pin),'assignments':len(pin['cards']),'source_groups':len({c['group'] for c in pin['cards'].values()}),
            'old_provenance':pin['old_provenance'],'author':AUTHOR,'source_and_prompt_sha256':pin['blobs'],
            'inputs_and_first_wires':sha(pin['cards']),'unique_first_wires':150,
            'logical_induction_cache_hits':len(pin['first_donors']),'caps':pin['limits'],'model':pin['model'],
            'journal_index_count':len(pin['journals']),'b2_static_freeze':STATIC_REG,'service':pin['service']}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('freeze','smoke','check','run','read'))
    cli.add_argument('--through',choices=(*NAMES[:2],'full'),default='full')
    cli.add_argument('--registration')
    args=cli.parse_args()
    os.umask(0o077)
    if args.action!='run':
        sys.addaudithook(offline)
    else:
        require(REG.is_file() and READ(REG)['freeze']==args.registration,'Exact registration required')
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        bundle=collect()
        pin=bundle[0]
        reg=registration(pin)
        if args.action=='freeze':
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,reg)
        require(pin==READ(PIN) and reg==READ(REG),'Registered trial changed')
        if args.action=='smoke':smoke(bundle)
        if args.action=='run' and not SETTLED.exists():
            with draws(pin,True) as physical:
                stages=Stages(pin,physical)
                result=pipeline(bundle,stages,args.through)
                if args.through=='full':
                    ext.PROBE.freeze(SETTLED,dict(result,freeze=sha(pin),plans=stages.plans,
                        ledger=physical.ledger,origins=physical.origins,dispatch=physical.stats))
                else:
                    ext.PROBE.freeze(PRIVATE/(args.through+'_CHECKPOINT.json'),result)
        if args.action=='read' or args.action=='run' and args.through=='full':
            with draws(pin,False) as physical:
                stages=Stages(pin,physical)
                result=pipeline(bundle,stages,'full')
                checked=dict(result,freeze=sha(pin),plans=stages.plans,ledger=physical.ledger,
                             origins=physical.origins,dispatch=physical.stats)
                require(READ(SETTLED)==checked and len(list(RUN.glob('*/visible/*/record.json')))==len(physical.ledger),
                        'Terminal replay differs')
                if args.action=='run':
                    ext.PROBE.freeze(HERE/'OUTCOMES.json',analyze(bundle,checked))
                require(READ(HERE/'OUTCOMES.json')==analyze(bundle,checked),'External matrix differs')
    print(json.dumps(reg,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
