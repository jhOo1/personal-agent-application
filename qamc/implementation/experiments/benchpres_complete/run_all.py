"""Run all 3,510 assignments. Resume using the same directory. No network without --live."""
from full import *
from concurrent.futures import as_completed
from contextlib import contextmanager
import os

def now():
    return time.strftime('%Y-%m-%d %H:%M:%S')

def pin(path,body):
    if path.exists():
        if read(path)!=body: raise RuntimeError('Frozen record mismatch: '+path.name)
    else:
        fill.save(path,body)

def job_id(job):
    i,m,k=job
    return f'{i:03d}-{m}-{k+1}'

def run_one(job,rows,roster,api,out):
    i,method,k=job
    label=job_id(job)
    dest=out/'scores'/(label+'.json')
    trace=[]
    def ask(stage,wire,parse=None,start=0):
        assert wire['model']==fill.SOURCE and wire['temperature']==(1.0 if stage=='Actor' else 0)
        threading.current_thread().pace_label=stage
        if api.api and api.api.aborted:
            raise RuntimeError('Transport paused')
        cap=16384 if stage in ('Actor','Selector') else 8192
        for n in range(start,3):
            request=dict(wire,max_tokens=cap)
            # Fresh draw slots for selectors and writers. Identical grader calls
            # may be reused for the very same answer and rubric.
            slot=f'draw-{k+1}' if stage in ('Selector','Actor') else 'judge'
            slot+=f'-attempt-{n}'
            args={key:v for key,v in request.items() if key not in ('stream','stream_options')}
            args['model']=fill.ACTIVE
            trace.append([stage,slot,fill.sha([slot,args])])
            try:
                raw=api.ask(slot,stage,request)
            except fill.Interrupted as ex:
                if str(ex).startswith('Truncated') and cap<32768:
                    cap=32768
                    continue
                if str(ex) in ('Empty answer','Invalid chat response') and n<2:
                    continue
                raise
            if parse is None: return raw
            try:
                return parse(raw)
            except (ValueError,TypeError,KeyError,AttributeError):
                if n==2: raise
        raise ValueError('No well-formed reply for '+stage)
    row=rows[i]
    answer=generate(row['prompt'],method,ask)
    if not isinstance(answer,str) or not answer.strip(): raise ValueError('Empty generation')
    identity=dict(**roster[i],method=method,draw=k+1,answer_sha256=fill.sha(answer))
    response=dict(**identity,answer=answer,trace=trace.copy())
    file=out/'answers'/(label+'.json')
    if not api.api: assert file.exists() and dest.exists()
    pin(file,response)
    grades,scores=score(row,answer,ask)
    result=dict(**identity,fields=grades,scores=scores,trace=trace)
    pin(dest,result)
    return label

def ordering(roster):
    # Interleave profiles and methods, preserving independent rounds.
    order=sorted(range(len(roster)),key=lambda i:fill.sha(['benchpres-all-v1',roster[i]['uid']]))
    pilot=[next(i for i in order if roster[i]['route']==r) for r in ('compiled','gate')]
    order=pilot+[i for i in order if i not in pilot]
    return [(i,m,k) for k in range(3) for i in order for m in METHODS]

def progress(out,state,finished,total,**extra):
    row=dict(time=now(),state=state,graded=finished,total=total,**extra)
    fill.save(out/'status.json',row)
    print(json.dumps(row),flush=True)

def process(root,rows,roster,live,limit):
    out=root/'receipts'
    jobs=ordering(roster)
    assert len(jobs)==len(set(jobs))==3510
    if live:
        for key in ('scores','answers','issues'):
            (out/key).mkdir(exist_ok=True,parents=True)
    registration=dict(source=EXPECTED,model=fill.ACTIVE,methods=list(METHODS),rounds=3,rows=roster,
                      generation_temperature=1,judge_temperature=0,selector_temperature=0,
                      writer_cap=16384,judge_cap=8192,overflow_cap=32768,
                      prompts=fill.sha([dg.DECIDE,dg.WRITE,dg.CONTEXT,GUIDANCE,SCORER['PREFERENCE_JUDGE'],SCORER['COMPLETENESS_JUDGE']]))
    if live: pin(out/'registration.json',registration)
    else: assert read(out/'registration.json')==registration
    planned=jobs[:limit]
    done={job_id(j) for j in planned if (out/'scores'/(job_id(j)+'.json')).is_file()} if live else set()
    if len(done)==len(planned): return True
    api=fill.Journal(out,live)
    api.resume=True
    for part in (planned[:6],planned[6:]):
        remaining=[j for j in part if job_id(j) not in done]
        if not remaining: continue
        workers=api.api.load_stage('letters',45) if live else 5
        failed=[]
        if live: progress(out,'running',len(done),3510)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            it=iter(remaining)
            pending={}
            def submit():
                job=next(it,None)
                if job is not None:
                    pending[pool.submit(run_one,job,rows,roster,api,out)]=job
            for _ in range(workers): submit()
            try:
                while pending:
                    f=next(as_completed(pending))
                    job=pending.pop(f)
                    try:
                        key=f.result()
                        done.add(key)
                    except (fill.Interrupted,ValueError,KeyError,TypeError) as er:
                        if not live or str(er)=='cooldown': raise
                        failed.append(job_id(job))
                        fill.save(out/'issues'/(job_id(job)+'.json'),dict(time=now(),error=type(er).__name__))
                        if len(failed)>=5: raise RuntimeError('Repeated malformed or failed requests')
                    if live and (len(done)%10==0 or len(done)==6):
                        progress(out,'running',len(done),3510,requests=api.api.request_counts)
                    submit()
            except BaseException:
                if live: api.api.aborted=True
                for p in pending:p.cancel()
                raise
        if len(part)==6 and failed: raise RuntimeError('Pilot incomplete')
    complete=len(done)==len(planned)
    if live: progress(out,'complete' if len(done)==3510 else 'pilot' if complete else 'incomplete',len(done),3510)
    else: print('Offline replay matched',len(done),flush=True)
    return complete

@contextmanager
def exclusive(root):
    import msvcrt
    with (root/'runner.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        try: yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--live',action='store_true')
    group.add_argument('--check',action='store_true')
    parser.add_argument('--limit',type=int,default=3510)
    args=parser.parse_args()
    assert 6<=args.limit<=3510
    root=args.root.resolve()
    rows,roster=dataset(root)
    if args.check: return verify(rows,roster)
    if not args.live:
        return process(root,rows,roster,False,args.limit)
    with exclusive(root):
        out=root/'receipts'
        strikes=0
        while True:
            start=len(list((out/'scores').glob('*.json')))
            try:
                if process(root,rows,roster,True,args.limit): break
                raise RuntimeError('Incomplete scores')
            except (RuntimeError,fill.Interrupted) as e:
                count=len(list((out/'scores').glob('*.json')))
                recent=(out/'timings.jsonl')
                events=[json.loads(line) for line in recent.read_text().splitlines()[-100:]] if recent.exists() else []
                if count>start+12: strikes=0
                strikes+=1
                fatal=any(x.get('status') in (401,402,403) or x.get('category') in ('budget','route') for x in events)
                if fatal or strikes>4 or 'Frozen' in str(e) or 'Pilot' in str(e) or 'Incomplete' in str(e) or 'malformed' in str(e):
                    progress(out,'stopped',count,3510,reason=type(e).__name__)
                    raise
                delay=max([120*strikes]+[v.get('limits',{}).get('retry-after',0) for v in events])
                progress(out,'backoff',count,3510,seconds=delay)
                time.sleep(delay)
        process(root,rows,roster,False,args.limit)
        if args.limit==3510:
            from settle_full import settle
            settle(out)

if __name__=='__main__': main()
