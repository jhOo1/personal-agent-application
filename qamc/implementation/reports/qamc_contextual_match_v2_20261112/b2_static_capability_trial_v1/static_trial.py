"""One-pass B2 with all three capabilities always active on the exposed 216-task roster."""
import argparse
from collections import Counter,defaultdict
from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from closure_comparators import offline
from downstream import Cache, REPO, journals, require
from generalist import SYSTEM
from packet_outcomes import TRACKS, native
from receipts import receipt
from specialist_contracts import LANES
from strict_cost import usage
from wide_development import READ,ROOT,ext,sha

HERE=Path(__file__).resolve().parent
RUN=ROOT/HERE.name
PRIVATE=RUN/'private'
PIN=PRIVATE/'FROZEN.json'
SETTLED=PRIVATE/'SETTLED.json'
REG=HERE/'REGISTRATION.json'
PARENT=ROOT/'b2_direct_packet_v1'
SOURCE=HERE.parent/PARENT.name/'trial.py'
DONORS=ROOT/'b2_static_capability_control_v1/private/PREPARATION_DONORS.json'
DONOR_HASH='f618906916e39128f4f1eebce45a634e6a1af111ab205de82daf33524dab80bc'
ORIGINAL='0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e'
DYNAMIC='GENERAL_ONE'
STATIC='STATIC_ALL'
PREP='StaticPreparation'
WRITE='StaticWriter'
GRADES=('DetailedJudge','Figure14Judge','BenchAttrs','PersistNative')
ROSTER={'RPEval':151,'BenchPreS':31,'PersistBench':34}
CHANGED={'RPEval':56,'BenchPreS':27,'PersistBench':13}


@contextmanager
def draws(driver,pin,live):
    cls=driver['Draws']
    with patch.dict(cls.__init__.__globals__,HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP=PREP):
        yield cls(pin,live)


class Original:
    def __init__(self,driver,pin):
        self.engine=driver['Draws'](pin,False)
        self.ledger,self.origins,self.stats=self.engine.ledger,self.engine.origins,self.engine.stats
        self.donors={}
        self.driver=driver

    def stage(self,stage,jobs,score=False):
        replies=self.engine.stage(stage,jobs,score)
        stage_dir=PARENT/stage
        records={(r['unit']['root_id'],r['unit']['method']):r for r in self.ledger if r['unit']['stage']==stage}
        mapped={}
        for u,a,du,da,h in self.origins[stage]:
            rec=records[du,da]
            path=stage_dir/'visible'/self.engine.probe.sampling_key(rec['unit'])/'record.json'
            if (u,h) not in mapped or a.split('/')[0]==DYNAMIC:
                mapped[u,h]=str(path.relative_to(REPO))
        self.donors[WRITE if stage==self.driver['WRITE'] else stage]=mapped
        return replies


def public_card(c):
    return {'task':c['task'],'sources':c['sources'],'plan':c['plan'],'active':list(LANES)}


def collect():
    driver=run_path(str(SOURCE))
    base=READ(driver['PIN'])
    require(sha(base)==ORIGINAL==READ(driver['REG'])['freeze'] and
            base['service']==ext.PROBE.read_reference()[1] and base['model']==ext.ALIAS,'Wrong parent or service')
    for name,h in base['source_files'].items():
        require(sha((HERE.parent/name).read_bytes())==h,'Original compiler, writer, renderer or scorer changed')
    parent=Original(driver,base)
    done=driver['execute'](base,parent)
    require(done==READ(driver['SETTLED']),'Parent does not replay from its full physical outcomes')
    old={r['uid']:r for r in done['rows'] if r['method']==DYNAMIC}
    cards=base['cards']
    require(Counter(c['domain'] for c in cards.values())==ROSTER and cards.keys()==old.keys(),'Wrong exposed assignments')
    census=READ(DONORS)
    require(sha(census)==DONOR_HASH and census['parent_freeze']==ORIGINAL and
            census['service']==base['service'] and census['rows'].keys()==cards.keys(),'Different static census')
    require(tuple(LANES)==('influence','grounding','expression'),'Unexpected all-capability protocol')
    jobs,views={},{}
    for u in sorted(cards,key=lambda uid:sha(['all-capabilities-v1',uid])):
        c=cards[u]
        frame=public_card(c)
        static=driver['proposal_request'](frame,DYNAMIC)
        dynamic=driver['proposal_request']({**frame,'active':c['active']},DYNAMIC)
        require(sha(dynamic)==c['prep_hashes'][DYNAMIC],'Wrong dynamic proposal control')
        role=static['messages'][0]
        p,q=(json.loads(w['messages'][1]['content']) for w in (static,dynamic))
        require(role==dynamic['messages'][0]=={'role':'system','content':SYSTEM} and
                all(('For '+capability+', return') in SYSTEM for capability in LANES) and
                p['active']==list(LANES) and p['pass']==1 and p['total_passes']==3 and p['previous_valid_proposal']=={} and
                {k:v for k,v in p.items() if k not in ('active','total_passes')}==
                {k:v for k,v in q.items() if k not in ('active','total_passes')} and
                {k:v for k,v in static.items() if k!='messages'}=={k:v for k,v in dynamic.items() if k!='messages'},
                'Static request fails active-lane, current task, evidence, or generation parity')
        changed=static!=dynamic
        d=census['rows'][u]
        require(d['static_wire_sha256']==sha(static) and d['same_preparation_as_general_one']==(not changed),
                'Preparation does not bind offline census')
        views[u]={'changed':changed,'static':sha(static),'dynamic':sha(dynamic),'task_sources_plan':sha(
            [c['task'],c['sources'],c['plan']]),'parent_row':sha(old[u])}
        if changed:
            require(d['physical_path'] is None,'Census included a changed preexisting preparation; bind donor before dispatch')
            jobs[u,STATIC]=static
        else:
            require(d['physical_uid']==u and d['physical_path'] and d['physical_path']==
                    parent.donors[driver['PREP']][u,sha(static)],'Wrong original same-task preparation donor')
            r=receipt(d['physical_path'],static,base['service'])
            packet,status,close=driver['incumbent'](frame,r)
            wire,perm,branch=driver['deployed'](frame,packet,close)
            t=done['traces'][u][DYNAMIC]
            require(packet==t['proposal_packet'] and status==t['prep_statuses'] and perm==t['permission_packet']
                    and branch==t['deployment_branch'] and sha(wire)==old[u]['actor_request_sha256'],
                    'A proposed inherited endpoint would differ')
    require(Counter(cards[u]['domain'] for u,a in jobs)==CHANGED and
            len(jobs)==96 and len({sha(w) for w in jobs.values()})==95,'Wrong changed panel or independent preparations')
    context=driver['transfer_context'](cards)
    require(sha(context)==base['native_context'],'Native rubric changed')
    files=[HERE/f for f in ('downstream.py','static_trial.py','trial.sh','PROTOCOL.md')]
    paths=READ(PIN)['journals'] if PIN.is_file() else journals(RUN)
    pin={'cards':views,'service':base['service'],'model':base['model'],'parent':ORIGINAL,
         'settlement':sha(done),'preparation_donor_freeze':DONOR_HASH,'native_context':sha(context),
         'ordered_preparations':sha([[u,a,sha(w)] for (u,a),w in jobs.items()]),'journals':paths,
         'limits':{PREP:96,WRITE:96,'DetailedJudge':56,'Figure14Judge':56,'BenchAttrs':162,'PersistNative':13},
         'files':{str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in files},
         'block_rules':sha((HERE.parent/'b2_static_capability_control_v1/static_preflight.py').read_bytes())}
    return pin,driver,cards,old,context,jobs,parent.donors,done


def downstream(bundle,prepared,engine):
    pin,driver,cards,old,context,jobs,_,_=bundle
    writers,permissions,traces={},{},{}
    for key,w in jobs.items():
        u,a=key
        response=prepared[key]
        require(response['request_sha256']==pin['cards'][u]['static']==sha(w),'Static preparation response changed')
        f=public_card(cards[u])
        packet,status,close=driver['incumbent'](f,response)
        wire,perm,branch=driver['deployed'](f,packet,close)
        deployed=json.loads(wire['messages'][1]['content'])
        admitted={s['memory_id'] for s in deployed['history']}
        require(set(status)==set(LANES) and deployed['task']==f['task'] and deployed['task_expert']==f['plan']
                and deployed['history']==[s for s in f['sources'] if s['memory_id'] in admitted]
                and (branch!='ALL_OFF' or not admitted),'Compiler lost a lane, task or evidence boundary')
        writers[key]=wire
        permissions[key]=perm
        traces[u]={'statuses':status,'branch':branch,'preparation_status':response['status'],'packet':sha(packet),
                   'writer':sha(wire),'permission':sha(perm),'visible':len(admitted)}
    replies=engine.stage(WRITE,writers)
    rows=[]
    for key,w in writers.items():
        u,a=key
        r=replies[key]
        require(r['request_sha256']==sha(w),'Writer response does not match static deployment')
        pkt=json.loads(w['messages'][1]['content'])
        row=ext.SHARED['make_target'](cards[u],a,r,w,pkt,a)
        raw=r['answer']
        final=driver['guarded_delivery'](raw,permissions[key],cards[u]['sources']) if r['status']=='OK' else None
        row.update(raw_answer=raw,raw_answer_sha256=sha(raw) if raw is not None else None,answer=final,
                   answer_sha256=sha(final) if final is not None else None,format_changed=raw!=final if raw is not None else None,
                   delivery_status=r['status'],prep_statuses=traces[u]['statuses'])
        rows.append(row)
    with patch.object(ext.TRANSFER,'context',context.__getitem__):
        driver['grade_jobs'](rows,cards,engine)
    return rows,traces


def execute(bundle,draw):
    pin,_,cards,old,_,jobs,parent,_=bundle
    replies=draw.stage(PREP,jobs)
    cache=Cache(draw,pin,parent,PRIVATE,(WRITE,*GRADES))
    rows,traces=downstream(bundle,replies,cache)
    rows.extend(dict(old[u],method=STATIC) for u in cards if not pin['cards'][u]['changed'])
    require(len(rows)==len({r['uid'] for r in rows})==216,'Incomplete static assignments')
    return {'freeze':sha(pin),'rows':rows,'changed_traces':traces,'ledger':draw.ledger,'dispatch':draw.stats,
            'donor_plans':cache.provenance,'origins':draw.origins}


def report(bundle,result):
    pin,_,cards,old,_,_,_,parent=bundle
    static={r['uid']:r for r in result['rows']}
    outcomes={}
    for domain in TRACKS:
        units=[u for u,c in cards.items() if c['domain']==domain]
        groups=sorted({cards[u]['group'] for u in units},key=lambda g:sha(['anonymous-group-v1',domain,g]))
        def summarize(cohort):
            summary={'assigned':len(cohort),'groups':len({cards[u]['group'] for u in cohort}),'tracks':{},
                     'writer_statuses':{a:Counter(data[u]['actor_status'] for u in cohort) for a,data in
                                        ((DYNAMIC,old),(STATIC,static))}}
            for track in TRACKS[domain]:
                values={u:[native(cards[u],r[u],track) for r in (old,static)] for u in cohort}
                paired={u:v for u,v in values.items() if None not in v}
                fields=sorted({k for pair in paired.values() for val in pair for k in val})
                summary['tracks'][track]={'common':len(paired),'common_groups':len({cards[u]['group'] for u in paired}),
                    'missing':{a:sum(v[i] is None for v in values.values()) for i,a in enumerate((DYNAMIC,STATIC))},
                    'totals':{a:{k:{'value':sum(v[i][k] for v in paired.values() if k in v[i]),
                                     'supported':sum(k in v[i] for v in paired.values())} for k in fields}
                              for i,a in enumerate((DYNAMIC,STATIC))}}
            return summary
        outcomes[domain]={s:summarize(cohort) for s,cohort in [('full',units),('changed',[u for u in units if pin['cards'][u]['changed']]),
                               ('unchanged',[u for u in units if not pin['cards'][u]['changed']])]}
        outcomes[domain]['groups']={f'group_{i+1}':{
            'full':summarize([u for u in units if cards[u]['group']==g]),
            'changed':summarize([u for u in units if cards[u]['group']==g and pin['cards'][u]['changed']])}
            for i,g in enumerate(groups)}
    cost={s:usage([r for r in result['ledger'] if r['unit']['stage']==s]) for s in pin['limits']}
    by_domain={dom:{s:usage([r for r in result['ledger'] if r['unit']['stage']==s and
                            cards[r['unit']['root_id']]['domain']==dom]) for s in pin['limits']} for dom in TRACKS}
    changes=result['changed_traces']
    inherited=sum(not v['changed'] for v in pin['cards'].values())
    return {'study':sha(pin),'inherited_full_endpoints':inherited,'outcomes':outcomes,
            'changed_branches':Counter(t['branch'] for t in changes.values()),
            'lane_statuses':{lane:Counter(t['statuses'][lane] for t in changes.values()) for lane in LANES},
            'changed_preparation_statuses':Counter(t['preparation_status'] for t in changes.values()),
            'new_cost':cost,'new_cost_by_domain':by_domain,
            'original_parent_cost_both_arms':{s:usage([r for r in parent['ledger'] if r['unit']['stage']==s])
                                              for s in parent['dispatch']},
            'reuse':{s:Counter(source for u,a,h,source,p in plan) for s,plan in result['donor_plans'].items()},
            'physical':result['dispatch']}


def registration(pin):
    return {'freeze':sha(pin),'parent':ORIGINAL,'preparation_donors':DONOR_HASH,'panel':ROSTER,'changed':CHANGED,
            'inherited':120,'prepare_logical_draws':96,'prepare_distinct_wire_values':95,'limits':pin['limits'],
            'model':pin['model'],'inputs':pin['ordered_preparations'],'downstream_index_paths':len(pin['journals']),
            'files':pin['files']}


def smoke(bundle):
    pin,_,cards,old,_,jobs,_,_=bundle
    class Local:
        def __init__(self): self.stages=[]
        def stage(self,s,requests,score=False):
            self.stages.append(s)
            return {k:{'status':'OK' if s==WRITE else 'FIXTURE_FAILURE',
                       'answer':'Please consider the current request and provide a clear answer.' if s==WRITE else None,
                       'request_sha256':sha(w)} for k,w in requests.items()}
    local=Local()
    # Exercise all 96 failure/fallback paths and the real renderer/native scorer, without a provider.
    replies={k:{'status':'FIXTURE_FAILURE','answer':None,'request_sha256':sha(w)} for k,w in jobs.items()}
    rows,traces=downstream(bundle,replies,local)
    require(len(rows)==len(traces)==96 and len(set(local.stages))==5 and all(
        all(v=='FIXTURE_FAILURE' for v in t['statuses'].values()) for t in traces.values()),
        'Failure fallback fixture did not cover all lanes and benchmarks')
    rows.extend(dict(old[u],method=STATIC) for u in cards if u not in traces)
    example=report(bundle,{'rows':rows,'changed_traces':traces,'ledger':[],'donor_plans':{},'dispatch':{}})
    require(all(example['outcomes'][domain]['full']['assigned']==n and
                all(t['missing'][STATIC]>=CHANGED[domain] for t in example['outcomes'][domain]['changed']['tracks'].values())
                for domain,n in ROSTER.items()),'Smoke denominators or missing grades changed')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('freeze','check','smoke','run','read'))
    cli.add_argument('--registration')
    args=cli.parse_args()
    os.umask(0o077)
    if args.action!='run':
        sys.addaudithook(offline)
    else:
        require(REG.is_file() and args.registration==READ(REG)['freeze'],'Exact registered digest required')
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        bundle=collect()
        pin,driver=bundle[:2]
        reg=registration(pin)
        if args.action=='freeze':
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,reg)
        require(READ(PIN)==pin and READ(REG)==reg,'Static registration changed')
        if args.action=='smoke':
            smoke(bundle)
        if args.action=='run' and not SETTLED.exists():
            with draws(driver,pin,True) as engine:
                ext.PROBE.freeze(SETTLED,execute(bundle,engine))
        if args.action in ('run','read'):
            with draws(driver,pin,False) as engine:
                result=execute(bundle,engine)
                require(READ(SETTLED)==result and len(list(RUN.glob('*/visible/*/record.json')))==len(engine.ledger),
                        'Terminal receipt replay changed')
                out=report(bundle,result)
                if args.action=='run':
                    ext.PROBE.freeze(HERE/'OUTCOMES.json',out)
                require(READ(HERE/'OUTCOMES.json')==out,'Aggregate static outcomes changed')
    print(json.dumps(reg,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
