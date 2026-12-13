"""Offline input checks and cached crossing of original and restricted writer inputs."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from evaluate import JUDGES, HERE, controlled, public, task_plan, Transport, digest, save
from prior import roster
from projected import cases,compact
from plan_test import Followup, grade_request, valid


def build(archive,old):
    base=Transport(old,True)
    traces=cases(archive,old)
    assert compact(traces)==json.loads((HERE/'projection_trace.json').read_bytes())
    observed=json.loads((HERE/'prior_full.json').read_bytes())
    original={(r['id'],r['role']):r for r in json.loads((HERE/'full.json').read_bytes())}
    jobs=[]
    for t,r,row in zip(traces,roster(archive),observed):
        if not t['trigger']:
            continue
        q,tag=t['id'],t['role']
        assert r['id']==q==row['id'] and r['tag']==tag==row['role']
        assert t['prior_equal'] and len(t['post_ids'])==1
        (h0,u0),(h1,u1)=t['pre'],t['post']
        assert h0!=h1 and u0!=u1
        ev=dict(original=(h0,u0),records=(h1,u0),uses=(h0,u1),joint=(h1,u1),bare=(h1,{}))
        plan=task_plan(r,base)
        wires={k:controlled(public(r)[0],plan,v) for k,v in ev.items()}
        assert len({digest(v) for v in wires.values()})==5
        saved=dict(joint=row['arms']['compiled'],bare=row['arms']['prior'])
        if tag=='C':
            saved['original']=original[q,tag]['arms']['off']
        for k,a in saved.items():
            assert digest(ev[k])==a['packet'] and digest(base.wire(wires[k]))==a['sha']
        jobs.append((r,wires,saved))
    assert len(jobs)==13 and sum(len(w)-len(s) for _,w,s in jobs)==32
    return jobs


def run(jobs,directory,offline,client=None):
    from pace import MeasuredClient, report
    api=Followup(directory,True)
    if not offline:
        api.client=client if client is not None else MeasuredClient(directory)
        # Separate unrelated request locks during high-concurrency scoring.
        from threading import Lock
        api.locks=[Lock() for _ in range(4099)]
    def batch(name,workers,f,items):
        if not offline:
            workers=api.client.load_stage(name,workers)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows=dict(zip(items,pool.map(f,items)))
        print(name,len(items),api.client.request_counts if api.client else 'offline',flush=True)
        return rows

    def render(job):
        i,k=job
        return api.wire(jobs[i][1][k])

    def grade(job):
        i,a,j,h=job
        return grade_request(api,jobs[i][0],a,j,h)

    def evaluate(indices,pilot):
        queries=sorted([(i,k) for i in indices for k in jobs[i][1] if k not in jobs[i][2]],key=digest)
        texts=batch('pilot_writer' if pilot else 'writer',12 if pilot else 24,render,queries)
        requests=sorted({(i,a,j,h) for (i,k),a in texts.items() if a
                         for j in JUDGES for h in ('use','suitable')},key=digest)
        if pilot:
            marks=batch('grade12',12,grade,requests)
        else:
            split=max(0,len(requests)-60)
            if not offline and not (directory/'cross.json').exists():
                api.client.new_window()
            marks=batch('grade30',30,grade,requests[:split])
            if not offline and not (directory/'cross.json').exists():
                api.client.new_window()
            marks.update(batch('grade45',45,grade,requests[split:]))
        result=[]
        for i in indices:
            r,wires,old=jobs[i]
            out=dict(id=r['id'],role=r['tag'],labels=r['roles'],arms={})
            for k in wires:
                if k in old:
                    value={f:old[k][f] for f in ('sha',*JUDGES)}
                else:
                    ans=texts[i,k]
                    value=dict(sha=digest(ans) if ans else None)
                    for j in JUDGES:
                        value[j]={h:marks.get((i,ans,j,h)) for h in ('use','suitable')}
                out['arms'][k]=value
            result.append(out)
        return result
    def check(i,r):
        return all(valid(arm) for k,arm in r['arms'].items() if k not in jobs[i][2])
    result=evaluate(range(3),True)
    save(directory/'cross_pilot.json',result)
    n=sum(check(i,r) for i,r in enumerate(result))
    print('Coverage pilot',n,'of 3',flush=True)
    if n<2:
        raise RuntimeError('Coverage gate not met')
    result.extend(evaluate(range(3,len(jobs)),False))
    save(directory/'cross.json',result)
    print('Complete new grades',sum(check(i,r) for i,r in enumerate(result)),len(result))
    if not offline:
        report(api.client.file)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('archive',type=Path)
    cli.add_argument('old',type=Path)
    cli.add_argument('directory',type=Path)
    cli.add_argument('--offline',action='store_true')
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    jobs=build(args.archive,args.old)
    print('13 natural projections, 33 archived response hashes checked',flush=True)
    if not args.check:
        run(jobs,args.directory,args.offline)
