from collections import Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys, json, argparse
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'profile_switch_v1'))
from evaluate import public, terminal, task_plan, controlled, core, PROMPTS, Transport, digest, save
from paired_advice_v1.run import select, WRITER, JUDGES, VERSION
from bench_completion.rpe import figure14_wire, parse_figure14
from pace import MeasuredClient, summary
from threading import Lock
from time import time

def prior(r,api):
    q,src=public(r)
    ctx=core.public(q,src)
    reply=api.wire(core.text_request(PROMPTS['IPE'],ctx.payload()))
    try:
        ranks=core.rankings(ctx,core.parse_object(reply))
        roles=''.join(ranks[s['memory_id']][0] for s in src)
        if len(roles)==len(src) and set(roles)<=set('ABC'):
            return roles
    except (KeyError, TypeError, AttributeError,ValueError):
        pass
    return None

def prepare(root):
    archive=root.parent/'rp.zip'
    cases, _, pilot=select(archive)
    with ZipFile(archive) as z:
        raw=json.loads(z.read(f'RPEval-{VERSION}/benchmark_dataset/explicit_preference/multi_testset.json'))
    local=Transport(root,True)
    prev={r['row']:r for r in json.loads((HERE.parent/'paired_advice_v1/outcomes.json').read_bytes())}
    rows={}
    for i,(q,h,y,_) in cases.items():
        r={'question':q,'history':h}
        assert list(h)==raw[i]['persona'] and q==raw[i]['question']
        action,a,ev=terminal(r,local,False)
        assert ev is not None and digest(a)==prev[i]['arms']['writer']['sha256']
        rows[i]=dict(r=r,route=action,ev=ev,raw=raw[i],original=digest(a))
    return rows,pilot

ARMS=('full','drive','both','compiled')
GRADERS=(WRITER,JUDGES[0])
P='mixed_prior_v1'
class Replay(Transport):
    def __init__(self,root,output,live):
        super().__init__(output,True)
        self.old=root/'calls'
        self.locks=[Lock() for _ in range(4099)]
        if live:
            other=root/'side_replay_dec13'/'timings.jsonl'
            if other.exists() and time()-other.stat().st_mtime<65:
                raise RuntimeError('Wait for the other run to settle')
            self.client=MeasuredClient(output)
    def call(self,args,size=None):
        assert size is None
        for trial in range(2):
            receipt=self.old/(digest([args,trial])+'.json')
            if receipt.exists():
                result=json.loads(receipt.read_bytes()).get('answer')
                if result:
                    return result
        if self.client and sum(self.client.request_counts)>=680:
            raise RuntimeError("Unexpected call volume, save and inspect")
        return super().call(args)

def complete(row):
    return all(s['answer'] and all(s['grade'][g] is not None for g in GRADERS)
               for s in row['arms'].values())

def run(root,out,phase,live):
    cases,pilot=prepare(root)
    assert len(cases)==len({s['r']['question'] for s in cases.values()})==47
    assert sum(len(s['r']['history']) for s in cases.values())==283 and len(pilot)==12
    if phase=='check':
        local=Transport(root,True)
        hits=Counter()
        for i,s in cases.items():
            for label,f in (('prior',prior),('plan',task_plan)):
                try:
                    if f(s['r'],local): hits[label]+=1
                except RuntimeError as e:
                    if 'Missing record' not in str(e): raise
        print(len(cases),'frozen answers and packets checked, cached',dict(hits))
        assert hits=={'prior':40,'plan':29}
        return
    if phase=='full':
        first=json.loads((out/'pilot.json').read_bytes())
        assert [s['row'] for s in first]==pilot and sum(map(complete,first))>=10
    ids=pilot if phase=='pilot' else pilot+[i for i in sorted(cases) if i not in pilot]
    api=Replay(root,out,live)
    def batch(tag,fn,jobs):
        items=sorted(set(jobs),key=digest)
        workers=api.client.load_stage(phase+'_'+tag,api.client.max_workers) if api.client else 6
        with ThreadPoolExecutor(max_workers=workers) as pool:
            res=dict(zip(items,pool.map(fn,items)))
        print(phase,tag,len(items),api.client.request_counts if api.client else 'replay',flush=True)
        return res
    def packet(i):
        s=cases[i]; r=s['r']
        task,src=public(r)
        ranks=prior(r,api)
        plan=task_plan(r,api)
        def choose(keep):
            return ([e for e,y in zip(src,ranks) if y in keep],{}) if ranks else None
        arm=dict(full=(src,{}),drive=choose('C'),both=choose('BC'),compiled=s['ev'])
        return task,plan,ranks,arm
    inputs=batch('read',packet,ids)
    requests={}
    for i,(task,plan,rank,arms) in inputs.items():
        static=set()
        for k,e in arms.items():
            if e is None: continue
            w=controlled(task,plan,e)
            requests[i,k]=w
            fields=json.loads(w['messages'][1]['content'])
            assert fields.pop('history')==e[0] and fields.pop('uses')==e[1]
            static.add(digest([{**w,'messages':None},w['messages'][0],fields]))
        assert len(static)==1
    texts=batch('writer',lambda job:api.wire(requests[job]),requests)
    grades={}
    # Construct only the grader prompt after the writer has finished.
    for (i,k),a in texts.items():
        if not a: continue
        raw=cases[i]['raw']
        for g in GRADERS:
            job=(i,digest(a),g)
            if job not in grades:
                req=figure14_wire(raw,a,root/'mgen_evaluator.tex')
                grades[job]=dict(model=g,temperature=0,max_tokens=16384,messages=req['messages'])
    def grade(job):
        i,_,_=job
        a=api.call(grades[job])
        if not a: return
        scores=parse_figure14(a,len(cases[i]['raw']['persona']))
        if scores['Micro'] is not None and scores['Macro'] is not None:
            return [int(scores['Micro']),int(scores['Macro'])]
    rated=batch('score',grade,grades)
    output=[]
    for i in ids:
        task,p,ranks,arms=inputs[i]
        row=dict(row=i,question=digest(task),labels=cases[i]['raw']['intent_type'],
                 route=cases[i]['route'],prior=ranks,plan=digest(p) if p else None,arms={})
        for k,e in arms.items():
            a=texts.get((i,k))
            row['arms'][k]=dict(input=digest(requests[i,k]) if e else None,
                seen=[int(v['memory_id'][1:]) for v in e[0]] if e else None,
                answer=digest(a) if a else None,
                grade={g:rated.get((i,digest(a),g)) for g in GRADERS})
        output.append(row)
    if phase=='full': assert output[:12]==first
    save(out/(phase+'.json'),output)
    print('Fully scored',sum(map(complete,output)),'of',len(ids),flush=True)
    if live:
        events=[json.loads(x) for x in (out/'timings.jsonl').read_text().splitlines()]
        print(summary(events),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('root',type=Path)
    a.add_argument('out',type=Path)
    a.add_argument('phase', choices=['check','pilot','full'])
    a.add_argument('--live',action='store_true')
    run(**vars(a.parse_args()))
