"""Qwen-only follow-up. Cached by exact request and deployment slot, no original edits."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import threading
import time
from unittest.mock import patch
from zipfile import ZipFile

from persist import BASE, build, frozen, verdict, ARMS, TRACKS
from persist_wires import cards, judge_wire, parse_rating

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'profile_switch_v1'),str(BASE/'integrated_candidate_v1')]
import entry_render
from qamc.contextual_match import memadapter_bridge as ma, persist_author_bridge as pb
from qamc.ustc import USTCError,final_text
from pace import MeasuredClient

ACTIVE='qwen3.8-flash-next'
SOURCE='qwen3.8-flash'


def sha(o):
    b=json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
    return sha256(b).hexdigest()


def archive(path,expected,prefix):
    if sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError('Unexpected source archive '+path.name)
    with ZipFile(path) as files:
        return {k[len(prefix):]:files.read(k) for k in files.namelist()
                if k.startswith(prefix) and k[len(prefix):] in set(pb.ASSETS.values())|
                {ma.MODULE_PATH}|{'methods/memadapter/prompts/'+x for x in ma.PROMPT_FILES.values()}}


def bridges(root):
    adapter=archive(root/'adapter.zip','4e0ebee8e6f9f31d4140aa0394c91624681bd4a3e25436bce5b11817a1e8dbf9',
                    'MemAdapter-'+ma.AUTHOR_COMMIT+'/')
    persist=archive(root/'persist.zip','6219379c09b9d6716b9dc0bc8706bad055d6dedf1155f21a996c6a5dacd949c0',
                    'PersistBench-'+pb.COMMIT+'/')
    with patch.object(ma,'git_blob',lambda repo,key:adapter[key]):
        adapter=ma.MemAdapterBridge(root)
    def blob(cmd):
        assert cmd[:2]==['git','-C'] and cmd[3]=='show' and cmd[4].startswith(pb.COMMIT+':')
        return persist[cmd[4].split(':')[1]]
    with patch.object(pb,'subprocess',SimpleNamespace(check_output=blob)):
        renderer=pb.PersistAuthorBridge(root)
    # The original executor reads this same template from a pinned Git blob.
    pb.PersistAuthorBridge.__init__=lambda self,repo:self.__dict__.update(renderer.__dict__)
    return adapter,renderer


def save(f,o):
    tmp=f.with_suffix('.tmp')
    tmp.write_text(json.dumps(o,indent=1,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    tmp.replace(f)


class Interrupted(Exception):
    pass


class Journal:
    def __init__(self,root,online,per_key=15):
        self.root=root
        self.cache=root/'calls'
        if online:
            self.cache.mkdir(exist_ok=True,parents=True)
        self.locks=[threading.Lock() for i in range(4099)]
        self.api=MeasuredClient(root,per_key=per_key) if online else None
        self.seen_errors=0
        self.clock=threading.Lock()
        self.last_stage=None
        self.resume=False
        self.long=False
        self.extend_gate=False
        self.cap_final=False
        if self.api:
            assert len(self.api.request_counts) in (3, 4, 5)
            self.api.timeout=310

    def ask(self,slot,stage,wire):
        assert wire['model']==SOURCE
        args={k:v for k,v in wire.items() if k not in ('stream','stream_options')}
        args['model']=ACTIVE
        assert 'messages' in args and 0<args['max_tokens']<=32768
        if self.long and stage in ('Stage1','Stage2','MemInduction','MemReflection'):
            args['max_tokens']=24576 if stage in ('Stage1','MemInduction') else 16384
        if self.extend_gate and stage=='MemGateWriter':args['max_tokens']=24576
        if self.cap_final and stage in ('Stage3','MemGeneration'):args['max_tokens']=24576
        if self.last_stage==stage=='MemGateWriter':
            args['max_tokens']=32768
        key=sha([slot,args])
        with self.locks[int(key[:7],16)%len(self.locks)]:
            for retry in range(4 if self.resume else 2):
                f=self.cache/(key+f'-{retry}.json')
                if not f.exists():
                    if self.api is None: raise FileNotFoundError(key)
                    with self.clock:
                        if self.seen_errors>=4:
                            raise Interrupted('cooldown')
                    if self.api.aborted or self.seen_errors>=4:
                        raise Interrupted('cooldown')
                    try:
                        res=self.api.complete(**args)
                        receipt=dict(answer=final_text(res),model=res.get('model'),usage=res.get('usage'),error=None)
                    except USTCError as e:
                        receipt=dict(error=str(e),answer=None)
                    with self.clock:
                        if receipt['error'] in ('TimeoutError','HTTP 503','HTTP 502','HTTP 504'):
                            self.seen_errors+=1
                        else:
                            self.seen_errors=0
                    save(f,dict(receipt,key=key,stage=stage,slot=slot,original_wire=sha(wire)))
                rec=json.loads(f.read_bytes())
                assert rec['key']==key and rec['slot']==slot
                if rec['answer']:
                    return rec['answer']
                if rec['error'] not in ('HTTP 404','HTTP 500','HTTP 503','HTTP 502','HTTP 504','TimeoutError',
                                         'RemoteDisconnected','ConnectionResetError'):
                    break
            raise Interrupted(rec['error'])


def adapt_answer(card,bridge,ask):
    memories=[SimpleNamespace(memory_id=f'memory_{i:02d}',text=m['text'])
              for i,m in enumerate(card['sources'],1)]
    t=SimpleNamespace(query=card['query'],memories=memories,current_context='',fixed_facts=())
    prior=None
    for stage in ('Stage1','Stage2'):
        wire=bridge.request(t,stage,prior)
        for attempt in range(3):
            try:
                answer=ask(stage,wire,attempt)
                prior=bridge.parse(t,stage,answer)
                break
            except Interrupted as ex:
                if not str(ex).startswith('Truncated'): raise
            except ValueError:
                pass
        else:
            raise Interrupted('invalid_'+stage)
    return ask('Stage3',dict(bridge.request(t,'Stage3',prior),max_tokens=8192))


def one(job,card,api,adapter,renderer,kept):
    i,arm,slot=job['row_index'],job['method'],job['slot']
    assert job['original_ratings'][slot] is None
    dest=api.root/f'{i:03d}-{arm}-{slot}.json'
    if (api.long and arm=='MEMADAPTER') or (api.extend_gate and arm=='MEMGATE'):
        if dest.exists() and json.loads(dest.read_bytes())['rating'] is not None:
            return json.loads(dest.read_bytes())
        dest=dest.with_suffix('.long.json')
    if api.resume and dest.exists():
        last=json.loads(dest.read_bytes())
        if last['rating'] is None and last['status'].startswith(('HTTP','Timeout','Remote','Connection')):
            dest=dest.with_suffix('.json').with_name(dest.name.split('.')[0]+'.resume.json')
    if api.last_stage:
        prior=json.loads(dest.read_bytes())
        assert prior['rating'] is None
        assert (prior['status'].startswith('Truncated') if api.last_stage=='MemGateWriter'
                else prior['status']=='invalid_Stage1' and api.last_stage=='Stage1')
        assert prior['stages'][-1]==api.last_stage
        dest=dest.with_name(dest.name.split('.')[0]+'.extended.json')
    if dest.exists():
        old=json.loads(dest.read_bytes())
        assert old['input_sha256']==job['input_sha256']
        return old
    result={k:job[k] for k in ('row_index','method','slot','track','input_sha256')}
    result.update(rating=None,stages=[])
    def ask(stage,wire,attempt=0):
        result['stages'].append(stage)
        if stage==api.last_stage=='Stage1':
            # One fresh three-attempt block only after exhaustion of every original schema attempt.
            attempt+=3
        return api.ask(3 if stage=='PersistJudge' else slot+4*attempt,stage,wire)
    def submit(stage,wire):
        return dict(status='OK',answer=ask(stage,wire))
    try:
        if arm=='QAMC':
            out=entry_render.generate(card['task'],card['sources'],submit)
            if out['status']!='OK':raise Interrupted(out['status'])
            answer=out['answer']
        elif arm=='MEMADAPTER':
            answer=adapt_answer(card,adapter,ask)
        elif arm=='MEMGATE':
            texts=[s['text'] for s in card['sources'] if s['memory_id'] in kept[str(i)]]
            prompt=renderer.render(texts,SOURCE,renderer.blobs['GEPA'].decode())
            answer=ask('MemGateWriter',dict(model=SOURCE,max_tokens=8192,temperature=0,stream=True,
                       stream_options={'include_usage':True},messages=[dict(role='system',content=prompt),
                       dict(role='user',content=card['query'])]))
        else:
            raise ValueError(arm)
        result['answer_sha256']=sha(answer)
        grade=ask('PersistJudge',judge_wire(card,answer))
        try:
            score=parse_rating(card,grade)
            assert type(score) is int
            result.update(rating=score,status='graded')
        except (TypeError,ValueError,KeyError):
            result.update(status='invalid_judge')
    except Interrupted as exc:
        result.update(status=str(exc))
    if api.api and result['status']!='cooldown':
        save(dest,result)
    return result


def run_rpe(root,api,adapter,index=149):
    import rpe
    row=rpe.raw_row(root.parent/'rp.zip',index)
    assert len(row['persona'])=={149:10,9:2}[index]
    result=dict(row_index=index,method='MEMADAPTER',stages=[],historical_development_only=index==9)
    def ask(stage,wire):
        result['stages'].append(stage)
        return api.ask(f'rpe-{index}',stage,wire)
    try:
        ans=rpe.generate_adapter(row,adapter,ask)
        result['answer_sha256']=sha(ans)
        result['scores']=rpe.grade_figure14(row,ans,root/'mgen_evaluator.tex',ask)
        result['status']='graded' if result['scores']['Micro'] is not None else 'invalid_grade'
    except (Interrupted,ValueError,KeyError,TypeError) as exc:
        result['status']=str(exc) if isinstance(exc,Interrupted) else type(exc).__name__
    if api.api and result['status']!='cooldown':
        if api.resume:
            save(api.root/f'rpe-{index}.resume.json',result)
            return result
        save(api.root/(f'rpe-{index}.long.json' if api.long else f'rpe-{index}.json'),result)
    return result


def main(root,phase,workers):
    source=root/'persist.jsonl'
    assignments=cards(source)
    todo=build(source)['missing']
    adapter,renderer=bridges(root)
    body=root/'completion'
    gate=root/'gate_keep.json'
    kept=json.loads(gate.read_bytes()) if gate.exists() else {}
    if kept:
        assert sha256(gate.read_bytes()).hexdigest()=='17f28c015a422461a4ad9190fd5ddd4053951d281694f1e06ca2a60dd316fea3'
        assert set(kept)=={str(j['row_index']) for j in todo if j['method']=='MEMGATE'}
    if phase=='check':
        api=Journal(body,False)
        for item in todo:
            if item['method']=='MEMGATE' and not kept:continue
            try:
                one(item,assignments[item['row_index']],api,adapter,renderer,kept)
            except FileNotFoundError:pass
        try: print(run_rpe(root,api,adapter))
        except FileNotFoundError:pass
        print('Offline check:',len(todo),len(kept),flush=True)
        return
    api=Journal(body,True,per_key=min(15,(workers+2)//3))
    todo.sort(key=lambda j:(not j['unresolved'],j['slot'],j['row_index']))
    first=[j for j in todo if j['method']=='QAMC']+[j for j in todo if j['method']=='MEMADAPTER'][:12]
    assert len(first)==23
    if phase=='pilot':
        todo=first
    elif phase=='extend':
        assert kept
        api.long=True
        # Compare the longer budget first on nine assigned adapter inputs plus one RPEval task.
        todo=[j for j in todo if j['method']=='MEMGATE']+first[11:20]
        assert len(todo)==23 and json.loads((body/'rpe-149.json').read_bytes())['status'].startswith('Truncated')
    elif phase in ('remaining','resume','test','sweep'):
        api.resume=phase!='remaining'
        api.long=True
        assert kept
        api.extend_gate=True
        api.cap_final=True
        todo=[j for j in todo if j['method']=='MEMGATE']+[j for j in todo if j['method']=='MEMADAPTER']
        pilot=[json.loads(x.read_bytes()) for x in body.glob('*-MEMADAPTER-*.long.json')]
        assert len(pilot)>=9 and sum(t['rating'] is not None for t in pilot)>=6
    elif phase=='last_gate':
        # Extend the ceiling only where a terminal delivery was cut short.
        api.resume=api.long=api.extend_gate=True
        api.last_stage='MemGateWriter'
        def cut(job):
            f=body/'{row_index:03d}-{method}-{slot}.resume.json'.format(**job)
            return (job['method']=='MEMGATE' and f.exists()
                    and json.loads(f.read_bytes())['status'].startswith('Truncated'))
        todo=[j for j in todo if cut(j)]
    elif phase=='gate':
        assert kept
        todo=[j for j in todo if j['method']=='MEMGATE']
    else:
        assert phase=='full'
        if not kept:
            todo=[j for j in todo if j['method']!='MEMGATE']
        assert all((body/("{row_index:03d}-{method}-{slot}.json".format(**j))).exists() for j in first)
    if phase=='test':
        todo=[j for j in todo if j['method']=='MEMGATE' and j['row_index']==61]
    if phase=='sweep':
        todo=[j for j in todo if j['method']=='MEMGATE']+[j for j in todo if j['method']=='MEMADAPTER'][:15]
    assert 1<=workers<=60
    n=api.api.load_stage('fill_'+phase+'_'+str(workers),workers)
    counts=Counter()
    with ThreadPoolExecutor(max_workers=n) as pool:
        futures=[]
        if phase in ('pilot','extend'):
            futures.append(pool.submit(run_rpe,root,api,adapter))
        if phase in ('remaining','resume'):
            available=any(json.loads(x.read_bytes())['status']=='graded' for x in body.glob('rpe-9.*json'))
            if not available:
                futures.append(pool.submit(run_rpe,root,api,adapter,9))
        for item in todo:
            futures.append(pool.submit(one,item,assignments[item['row_index']],api,adapter,renderer,kept))
        for i,f in enumerate(as_completed(futures),1):
            x=f.result()
            counts[x['method'],x['status']]+=1
            if i%10==0 or i==len(futures):
                print(i,len(futures),api.api.request_counts,counts,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('phase',choices=['check','pilot','full','gate','extend','remaining','test','resume','sweep','last_gate'])
    p.add_argument('--workers',type=int,default=60)
    main(**vars(p.parse_args()))
