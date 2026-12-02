"""Frozen Qwen terminal comparison on 216 exposed tasks. Only explicit run may dispatch."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import json
import os
import sqlite3
from pathlib import Path
from runpy import run_path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'b2_independent_admission_v1'))
import trial as previous
from closure_audit import GradeCapture, transfer_context
from downstream import historical
from empty_delivery import ARMS, eligible, writer_options
from packet_outcomes import native, TRACKS
from receipts import receipt
from regression import grade_jobs, guarded_delivery
from strict_cost import usage

read,sha,require,ext = previous.read,previous.sha,previous.require,previous.ext
REPO,ROOT,BASE = previous.REPO,previous.ROOT,previous.BASE
RUN=ROOT/HERE.name
PRIVATE=RUN/'private'
PIN,REG,SETTLED=PRIVATE/'FROZEN.json',HERE/'REGISTRATION.json',PRIVATE/'SETTLED.json'
GENERAL, GRADES, WRITER = previous.GENERAL, previous.GRADES, 'EmptyWriter'
STAGES=(WRITER,*GRADES)


def build_row(u,a,c,response,wire,permissions,base):
    r=dict(uid=u,method=a,benchmark=c['domain'],stratum=c['stratum'],group=c['group'],
           actor_status=response['status'],actor_request_sha256=sha(wire),answer=None,answer_sha256=None,score=None)
    require(response['request_sha256']==sha(wire),'Writer answer belongs to a different request')
    if response['status']!='OK':return r,False
    raw=response['answer']
    require(isinstance(raw,str) and raw.strip(),'Empty successful answer')
    text=guarded_delivery(raw,permissions,c['sources'])
    r.update(raw_answer_sha256=sha(raw),answer=text,answer_sha256=sha(text))
    if text==base['answer']:
        for key in ('score','scores','judge_statuses','score_error','raw_scores'):
            if key in base:r[key]=base[key]
        return r,False
    return r,True


def grade_inputs(rows,cards,ctx):
    capture=GradeCapture()
    with patch.object(ext.TRANSFER,'context',ctx.__getitem__):
        grade_jobs(rows,cards,capture)
    pools={s:{} for s in GRADES}
    for (u,a,field),w in capture.jobs.items():
        domain=cards[u]['domain']
        stage=field if domain=='RPEval' else 'BenchAttrs' if domain=='BenchPreS' else 'PersistNative'
        pools[stage][u,a if domain=='RPEval' else a+'/'+field]=w
    return pools


def projected(path,attribute,ids):
    with sqlite3.connect(':memory:') as db:
        sql="""SELECT value FROM json_each(?,?) WHERE json_extract(value,'$[0]') IN
               (SELECT value FROM json_each(?)) ORDER BY CAST(key AS INTEGER)"""
        return [json.loads(row) for row, in db.execute(sql,(path.read_bytes(),attribute,json.dumps(sorted(ids))))]


def archived_native_grades(cards,possible,pools,service):
    """Join logical native assignment, exact graded answer/wire, and original first physical draw."""
    enrolled={u for u,c in cards.items() if c['domain']=='RPEval'}
    answers={(r['uid'],r['method']):r['answer'] for r in possible}
    results={}
    for folder_name in ('qwen_fixed_judge_wide_v1','qwen_fixed_judge_crossover_v1'):
        folder=ROOT/folder_name
        private=folder/'private'
        entries=projected(private/'FROZEN.json','$.wires',enrolled)
        for t in GRADES[:2]:
            paths={(u,a): (REPO/r['archive']).parent/'visible'/r['archive_unit']/'record.json'
                   for u,a,r in projected(private/(t+'_ARCHIVE.json'),'$',enrolled)}
            dbpath=folder/t/'samples.sqlite'
            if dbpath.exists():
                with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
                    sql="""SELECT unit_key,json_extract(unit_json,'$.root_id'),json_extract(unit_json,'$.method') FROM samples
                           WHERE json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
                    for key,u,a in db.execute(sql,(json.dumps(sorted(enrolled)),)):
                        paths[u,a]=folder/t/'visible'/key/'record.json'
            first={}
            for u,track,a,ah,old,w in entries:
                if track!=t:continue
                h=sha(w)
                first.setdefault(h,(u,a))
                k=u,ARMS[0]
                if a!='NATIVE' or k not in pools[t] or pools[t][k]!=w or ah!=sha(answers[k]):continue
                p=paths.get(first[h])
                if not p:continue
                reply=receipt(str(p),w,service)
                require(reply['status']!='PENDING_DELIVERY_UNKNOWN','Pending native grade')
                results.setdefault((u,h),str(p.relative_to(REPO)))
    return results


def collect():
    f=read(BASE/'private/FROZEN.json')
    old=read(BASE/'private/SETTLED.json')
    require(sha(f)==old['freeze']==previous.parent.ORIGINAL and f['service']==ext.PROBE.read_reference()[1],
            'Baseline roster or current service differs')
    base,inputs,_,_=previous.original_endpoints(f,old)
    cards=f['cards']
    jobs={}
    for u,(task,w,pkt,permissions) in inputs.items():
        options=writer_options(w,pkt)
        if not eligible(pkt):
            require(not options,'Nonempty task changed')
            continue
        first,second=(options[a] for a in ARMS)
        require(set(options)==set(ARMS) and second['messages'][1]['content']==task.query and
                {k:v for k,v in first.items() if k!='messages'}=={k:v for k,v in second.items() if k!='messages'}
                and first['messages'][0]==second['messages'][0] and
                (first['model'],first['temperature'],first['max_tokens'])==(f['model'],0,4096),
                'Candidate budgets, system or literal query mismatch')
        for a in ARMS:jobs[u,a]=options[a]
    triggered=Counter(cards[u]['domain'] for u,a in jobs if a==ARMS[0])
    require(triggered=={'RPEval':60,'PersistBench':10},'Unexpected trigger assignment')
    prior=read(PIN) if PIN.exists() else None
    if prior:index=prior['journals']
    else:
        with patch.object(previous,'HERE',HERE):index=previous.journals()
    ctx=transfer_context(cards)
    aliases=previous.grade_aliases(cards,old)
    preflight={}
    other_service={}
    def bind(stage,pool):
        if prior:
            entries=prior['preflight'][stage]
            hits={(u,a):p for u,a,h,p in entries if p}
            old_only=prior['other_service_only'][stage]
        else:
            hits,other=previous.archive(pool,index,f['service'],cards,stage,aliases)
            if stage==WRITER:
                # Use the same task-first, then earliest exact-wire selection as the prior 55-task audit.
                hits=historical(pool,set(cards)|{sha(w) for w in pool.values()},index,f['service'])
            old_only={a:sum(sha(w) in other and (u,b) not in hits for (u,b),w in pool.items() if b==a)
                      for a in {a for u,a in pool}}
        preflight[stage]=previous.donor_plan(pool,hits)
        other_service[stage]=old_only
        for k,p in hits.items():receipt(p,pool[k],f['service'])
        return hits
    used=bind(WRITER,jobs)
    possible=[]
    for (u,a),p in used.items():
        w=jobs[u,a]
        r,changed=build_row(u,a,cards[u],receipt(p,w,f['service']),w,inputs[u][3],base[u])
        if changed:possible.append(r)
    pools=grade_inputs(possible,cards,ctx)
    native_paths=archived_native_grades(cards,possible,pools,f['service'])
    aliases.update(native_paths)
    caps={WRITER:len({sha(w) for k,w in jobs.items() if k not in used})}
    for stage,pool in pools.items():
        known=bind(stage,pool)
        caps[stage]=len({(u,sha(w)) for (u,a),w in pool.items() if (u,a) not in known})
    for u,a in jobs.keys()-used.keys():
        if cards[u]['domain']=='RPEval':
            for t in GRADES[:2]:caps[t]+=1
        else:caps['PersistNative']+=1
    source_paths=[HERE/n for n in ('empty_trial.py','run.sh','empty_delivery.py','PROTOCOL.md')]
    source_paths.extend([Path(previous.__file__),Path(sys.modules['empty_delivery'].templates.__globals__['__file__']),
                         previous.parent.SOURCE,HERE.parent/'routed_expert_extension_roster_v1/extension_trial.py'])
    from qamc.contextual_match.rpr_appendix import templates
    origin_paths=previous.by_physical(BASE,old)
    baseline_times=[read(REPO/origin_paths['PacketWriter',du,da])['started_unix']
                    for u,a,du,da,h in old['physical_origins']['PacketWriter'] if a==GENERAL and (u,ARMS[0]) in jobs]
    archives={s:{(u,a):p for u,a,h,p in preflight[s] if p} for s in GRADES}
    by_task={r['uid']:r for r in possible if r['method']==ARMS[0] and r['benchmark']=='RPEval'}
    observed={}
    for t in GRADES[:2]:
        totals=[0,0,0,0]
        for k,w in pools[t].items():
            u,a=k
            if a!=ARMS[0] or k not in archives[t]:continue
            reply=receipt(archives[t][k],w,f['service'])
            gc=ext.RPE_HELP['CROSS']['score'](reply,cards[u]['positions'],t)
            r={**by_task[u],'scores':{t:gc}}
            v,b=native(cards[u],r,t),native(cards[u],base[u],t)
            if b is not None and v is not None:
                for i,value in enumerate((1,cards[u]['positions'],b['primary'],v['primary'])):totals[i]+=value
        observed[t]=dict(zip(('tasks','positions','GENERAL_ONE',ARMS[0]),totals))
    pin=dict(parent=sha(f),settlement=sha(old),service=f['service'],model=f['model'],native_context=sha(ctx),
             writer_parameters={'candidate':{'temperature':0,'max_tokens':4096},'baseline':{'temperature':0,'max_tokens':8192}},
             author_template_hash=sha(templates()['Actor']),journals=index,preflight=preflight,other_service_only=other_service,
             baseline_triggered_start_unix_range=[min(baseline_times),max(baseline_times)],known_before_freeze=observed,
             limits=caps,code={str(p.relative_to(REPO)):sha(p.read_bytes()) for p in source_paths},
             cards={u:dict(domain=c['domain'],eligible=(u,ARMS[0]) in jobs,writer=base[u]['actor_request_sha256'],
                           source_task=sha([c['task'],c['sources']]),permission=sha(inputs[u][3])) for u,c in cards.items()})
    return pin,cards,base,inputs,jobs,ctx,aliases


def registration(pin):
    report={}
    for stage,entries in pin['preflight'].items():
        table={}
        for arm in ARMS:
            rows=[(u,h,p) for u,a,h,p in entries if a.split('/')[0]==arm]
            times=[read(REPO/p)['started_unix'] for u,h,p in rows if p]
            table[arm]=dict(logical=len(rows),distinct_request_hashes=len({h for u,h,p in rows}),
                            same_service_receipts=sum(bool(p) for u,h,p in rows),distinct_physical=len({p for u,h,p in rows if p}),
                            receipt_start_unix_range=[min(times),max(times)] if times else None,
                            missing_requests=len({(u,h) if stage in GRADES else h for u,h,p in rows if not p}))
        report[stage]=table
    return dict(freeze=sha(pin),service=pin['service'],model=pin['model'],parent=pin['parent'],
                assigned_per_method=previous.parent.ROSTER,triggered_per_method={'RPEval':60,'BenchPreS':0,'PersistBench':10},
                baseline_triggered_start_unix_range=pin['baseline_triggered_start_unix_range'],
                known_before_freeze=pin['known_before_freeze'],parameters=pin['writer_parameters'],potential_reuse=report,new_physical_upper_bounds=pin['limits'],
                other_service_only=pin['other_service_only'],files=pin['code'],template_sha256=pin['author_template_hash'])


class Cache:
    def __init__(self,pin,engine,aliases):
        self.pin,self.engine,self.aliases=pin,engine,aliases
        self.plans,self.bindings={},{}
    def stage(self,stage,jobs,score=False):
        pin=self.pin
        require(stage in STAGES and score==(stage in GRADES) and stage not in self.plans,'Invalid or repeated stage')
        pool=pin['preflight'][stage]
        known={(u,h):p for u,a,h,p in pool}
        resolved={(u,a):p for u,a,h,p in pool if p} if stage==WRITER else {}
        if stage==WRITER:
            require(pool==previous.donor_plan(jobs,resolved),'Writer assignment or wire differs')
        else:
            path=PRIVATE/(stage+'_DONORS.json')
            if self.engine.live and not path.exists():
                missing={k:w for k,w in jobs.items() if (k[0],sha(w)) not in known}
                resolved,_=previous.archive(missing,pin['journals'],pin['service'],pin['cards'],stage,self.aliases)
                resolved.update({k:known[k[0],sha(w)] for k,w in jobs.items() if known.get((k[0],sha(w)))})
                ext.PROBE.freeze(path,previous.donor_plan(jobs,resolved))
            registered=read(path)
            resolved={(u,a):p for u,a,h,p in registered if p}
            require(registered==previous.donor_plan(jobs,resolved),'Native grade selection changed')
        reuse={k:receipt(p,jobs[k],pin['service']) for k,p in resolved.items()}
        links,reps={},{}
        for k,w in jobs.items():
            if k not in reuse:
                key=(k[0],sha(w)) if score else sha(w)
                links[k]=reps.setdefault(key,k)
        with patch.dict(type(self.engine).__init__.__globals__,PREP=stage if score else 'no_independent_redraw'):
            fresh=self.engine.stage(stage,{k:jobs[k] for k in reps.values()},score=score)
        loc=previous.by_physical(RUN,{'ledger':self.engine.ledger})
        new={(u,a):loc[stage,du,da] for u,a,du,da,h in self.engine.origins[stage]}
        plan=previous.donor_plan(jobs,resolved)
        self.plans[stage]=plan
        self.bindings[stage]=[[u,a,h,p or new[links[u,a]]] for u,a,h,p in plan]
        return {**reuse,**{k:fresh[v] for k,v in links.items()}}


def execute(bundle,cache):
    pin,cards,base,inputs,jobs,ctx,_=bundle
    first=cache.stage(WRITER,jobs)
    choices,rows,tograde=[],[],[]
    for u,c in cards.items():
        for a in ARMS:
            if (u,a) in jobs:
                r,changed=build_row(u,a,c,first[u,a],jobs[u,a],inputs[u][3],base[u])
                status={'action':'REPLACE','grade_origin':'first_draw_failure'}
                if changed:
                    tograde.append(r)
                    status['grade_origin']='bound_native_grades'
                elif r['actor_status']=='OK':status['grade_origin']='same_task_same_baseline_delivery'
            else:
                r={**base[u],'method':a}
                status={'action':'KEEP','grade_origin':'inherited_baseline'}
            rows.append(r)
            choices.append([u,a,status])
    with patch.object(ext.TRANSFER,'context',ctx.__getitem__):
        grade_jobs(tograde,cards,cache)
    return {'rows':rows,'choices':choices}


def analyze(bundle,result):
    # The previous frozen trial's metric implementation expects estimator statistics and the name CLOSE
    # for a changed writer. Adapt its input projection here, never its recorded decisions or artifacts.
    translated={**result,'choices':[[u,a,{**v,'estimator_status':'NOT_APPLICABLE',
                                        'action':'KEEP' if v['action']=='KEEP' else 'CLOSE'}] for u,a,v in result['choices']]}
    with patch.multiple(previous,KINDS=ARMS,WRITER=WRITER):
        public=previous.evaluate(bundle,translated)
        public['policy_cost']=previous.policy_cost(bundle,translated)
    public.pop('estimator_statuses')
    for by_domain in public['decisions'].values():
        for counts in by_domain.values():counts['REPLACE']=counts.pop('CLOSE',0)
    public['writer_statuses']={a:dict(Counter(r['actor_status'] for r in result['rows']
                              if r['method']==a and bundle[0]['cards'][r['uid']]['eligible'])) for a in ARMS}
    public['policy_cost']['grading_changed_deliveries']=public['policy_cost'].pop('grading_closed_changed_deliveries')
    public['policy_cost']['interpretation']='All inherited upstream work is charged. Changed deliveries alone require grading; identical original deliveries inherit their original grades.'
    public['terminal_writer_origins']={}
    for a in ARMS:
        scheduled={(u,k):p for u,k,h,p in result['plans'][WRITER]}
        resolved=[(scheduled[u,k] is not None,read(REPO/p)['started_unix'])
                  for u,k,h,p in result['bindings'][WRITER] if k==a]
        public['terminal_writer_origins'][a]={}
        for saved,label in ((True,'archived'),(False,'fresh')):
            times=[stamp for prior,stamp in resolved if prior==saved]
            public['terminal_writer_origins'][a][label]={'logical':len(times),
                       'receipt_start_unix_range':[min(times),max(times)] if times else None}
    public['equal_budget_comparison']=equal_budget(bundle,result)
    return public


def equal_budget(bundle,result):
    pin,cards,base,*_ = bundle
    rows={(r['uid'],r['method']):r for r in result['rows']}
    comparison={}
    for domain,tracks in TRACKS.items():
        ids=[u for u,c in cards.items() if c['domain']==domain]
        comparison[domain]={}
        for name,subset in [('all',ids),('triggered',[u for u in ids if pin['cards'][u]['eligible']])]:
            summary={}
            for t in tracks:
                values={(u,a):native(cards[u],rows[u,a],t) for u in subset for a in ARMS}
                paired=[u for u in subset if all(values[u,a] is not None for a in ARMS)]
                groups=defaultdict(int)
                lower=upper=0
                for u in subset:
                    left,right=(values[u,a] for a in ARMS)
                    if left is not None and right is not None:
                        groups[cards[u]['group']]+=left['primary']-right['primary']
                    if not pin['cards'][u]['eligible']:continue
                    # Triggered domains have bounded Match or a single binary passing event.
                    maximum=cards[u]['positions'] if domain=='RPEval' else 1
                    lower+=(left['primary'] if left else 0)-(right['primary'] if right else maximum)
                    upper+=(left['primary'] if left else maximum)-(right['primary'] if right else 0)
                delta=list(groups.values())
                summary[t]=dict(assigned=len(subset),paired=len(paired),
                                missing={a:sum(values[u,a] is None for u in subset) for a in ARMS},
                                paired_capacity=sum(values[u,ARMS[0]]['positions'] for u in paired),
                                paired_primary={a:sum(values[u,a]['primary'] for u in paired) for a in ARMS},
                                native_minus_plain_bounds=[lower,upper],paired_groups=len(groups),
                                group_signs=Counter('win' if x>0 else 'loss' if x<0 else 'tie' for x in delta),
                                leave_one_paired_group_out=[sum(delta)-max(delta),sum(delta)-min(delta)] if delta else None)
            comparison[domain][name]=summary
    return comparison


@contextmanager
def engine_for(pin,live):
    cls=run_path(str(previous.parent.SOURCE))['Draws']
    with patch.dict(cls.__init__.__globals__,HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP='no_independent_redraw'):
        yield cls(pin,live)


def smoke(bundle):
    jobs=bundle[4]
    class Fixture:
        def stage(self,stage,items,score=False):
            out={}
            for i,(k,w) in enumerate(items.items()):
                text=f'Offline fixture {k[1]}.' if stage==WRITER and i else None
                out[k]={'status':'OK' if text else 'SYNTHETIC_FAILURE','answer':text,'request_sha256':sha(w)}
            return out
    data=execute(bundle,Fixture())
    require(len(data['rows'])==432 and len(jobs)==140 and sum(v['action']=='KEEP' for u,a,v in data['choices'])==292,
            'Missing assigned paths')
    require(any(r['actor_status']=='SYNTHETIC_FAILURE' for r in data['rows']), 'Writer failure disappeared')
    for r in data['rows']:
        u=r['uid']
        if not bundle[0]['cards'][u]['eligible']:
            require(r=={**bundle[2][u],'method':r['method']},'Inherited outcome changed')
    equal_budget(bundle,data)
    # Run the actual native grade adapters with archived and synthetic writing inputs. Never use transport.
    class Local:
        def __init__(self):
            self.live,self.ledger,self.origins=True,[],{}
        def stage(self,stage,items,score=False):
            require(len(items)<=bundle[0]['limits'][stage],'Synthetic stage exceeds its registered ceiling')
            self.origins[stage]=[]
            for (u,a),w in items.items():
                unit=dict(root_id=u,method=a,stage=stage,replicate=0,protocol_sha256='fixture')
                self.ledger.append({'unit':unit})
                self.origins[stage].append([u,a,u,a,sha(w)])
            return Fixture().stage(stage,items,score)
    with tempfile.TemporaryDirectory() as tmp:
        with patch.dict(globals(),PRIVATE=Path(tmp)):
            cache=Cache(bundle[0],Local(),bundle[-1])
            result=execute(bundle,cache)
            require(set(cache.plans)==set(STAGES) and len(result['rows'])==432,'Incomplete local stage replay')
            equal_budget(bundle,result)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('check','smoke','freeze','run','read'))
    cli.add_argument('--registration')
    args=cli.parse_args()
    os.umask(0o077)
    if args.action!='run':sys.addaudithook(previous.offline)
    else:require(REG.exists() and args.registration==read(REG)['freeze'],'Exact registration required')
    PRIVATE.mkdir(parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        bundle=collect()
        pin=bundle[0]
        public=registration(pin)
        if args.action=='freeze':
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,public)
        if PIN.exists() or REG.exists():
            require(read(PIN)==pin and read(REG)==public,'Frozen experiment changed')
        if args.action=='smoke':smoke(bundle)
        if args.action in ('run','read'):
            require(PIN.exists(),'Prior registration required')
            def replay(live):
                with engine_for(pin,live) as engine:
                    cache=Cache(pin,engine,bundle[-1])
                    result=execute(bundle,cache)
                    return {**result,'plans':cache.plans,'bindings':cache.bindings,'freeze':sha(pin),
                            'dispatch':engine.stats,'ledger':engine.ledger}
            if args.action=='run' and not SETTLED.exists():ext.PROBE.freeze(SETTLED,replay(True))
            require(SETTLED.exists(),'No settlement available')
            checked=replay(False)
            require(read(SETTLED)==checked,'Physical replay differs')
            out=analyze(bundle,checked)
            if args.action=='run':ext.PROBE.freeze(HERE/'OUTCOMES.json',out)
            require(read(HERE/'OUTCOMES.json')==out,'Published results differ')
        print(json.dumps(public,sort_keys=True))


if __name__=='__main__':
    main()
