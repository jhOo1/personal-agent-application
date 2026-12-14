"""Collect fixed-writer decisions. The private cache is resumable and shared across arms."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from unittest.mock import patch

from grid import verify, digest
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'tie_choice_v1'),str(HERE.parent/'profile_switch_v1')]
import tie
import evaluate as ev
from pace import MeasuredClient, report

KEY='52deb13bd2b66d2c853a1c7d2e36ace4b2441d956c5d7d03fe80fe76cdc6e5a4'
ARMS=('empty','full','prior','broad','before','stripped','compiled','deployed')


def collect(public,api):
    task,src=public
    base=tie.run_one(public,api,ev)
    # Read exact requests for the first reader and planner from cache.
    cache=ev.Transport(api.root.parent,True)
    c=ev.core
    packet=c.public(task,src)
    iw=c.text_request(ev.PROMPTS['IPE'],packet.payload())
    pw=c.text_request(ev.PROMPTS['plan'],{'task':task},cap=4096)
    try:
        rank=c.rankings(packet,c.parse_object(cache.wire(iw)))
        roles=''.join(rank[s['memory_id']][0] for s in src)
        broad=([s for r,s in zip(roles,src) if r in 'BC'],{})
        assert [s['memory_id'] for r,s in zip(roles,src) if r=='C']==base['arms']['prior']['visible']
    except (ValueError,TypeError,KeyError,AttributeError):
        roles=broad=None
        assert base['arms']['prior']['visible'] is None
    try:
        plan=c.task_plan(cache.wire(pw))
    except (ValueError,TypeError,KeyError,AttributeError):
        plan=None
    assert (digest(plan) if plan else None)==base['plan']
    base['ranks']=roles
    if tie.trace.pairs:
        history, uses=tie.trace.pairs[0][0]
        assert digest((history,uses))==base['pre']
    else:
        ids=base['arms']['compiled']['visible']
        history=None if ids is None else [s for s in src if s['memory_id'] in ids]
    for name,evd in [('broad',broad),('before',(history,{}) if history is not None else None)]:
        ans=req=None
        if evd is not None:
            wire=ev.controlled(task,plan,evd)
            a={k:v for k,v in wire.items() if k not in ('stream','stream_options')}
            a['model']=ev.WRITER
            req=digest(a)
            ans=api.wire(wire)
            receipts=[]
            for n in (0,1):
                uid=digest([a,n])
                rec=json.loads((api.root/(uid+'.json')).read_bytes())
                receipts.append([uid,(rec.get('usage') or {}).get('total_tokens')])
                if rec.get('answer'):
                    assert rec['answer']==ans
                    break
            base['stages'].append(dict(stage='write_'+name,request=req,attempts=receipts))
        base['arms'][name]=dict(request=req,answer=digest(ans) if ans else None,choice=tie.choose(ans),
            packet=digest(evd) if evd else None,visible=[s['memory_id'] for s in evd[0]] if evd else None)
    return base


def enough(rows):
    valid=[sum(r['arms'][k]['choice'] is not None for r in rows) for k in ARMS]
    return len(rows)==8 and min(valid)>=7 and all(a['plan']==b['plan'] for a,b in zip(rows[::2],rows[1::2]))


@contextmanager
def single_owner(folder):
    import msvcrt
    with (folder/'collect.lock').open('a+b') as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try: yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)


def run(phase,folder,live):
    assert ev.WRITER=='qwen3.8-flash-next'
    data=verify()
    assert digest(data)==KEY
    for (task,src),gold in data:
        wire=ev.controlled(task,None,(src,{}))
        assert wire['temperature']==0 and 'winner' not in json.dumps(wire)
    if phase=='check':
        print('Frozen tasks / writer serialization OK',KEY,flush=True)
        return
    folder=folder.resolve()
    assert not folder.is_relative_to(HERE.parents[3])
    if not live: assert (folder/'calls').is_dir()
    folder.mkdir(exist_ok=True,parents=True)
    with single_owner(folder):
        api=ev.Transport(folder,True)
        observer=tie.observe(ev.exclusion_policy.exclusion_writer)
        def execute(jobs,live=False):
            order=sorted(range(len(jobs)),key=lambda j:digest(['schedule',jobs[j][0]]))
            threads=min(24,len(order))
            if live:
                api.client=MeasuredClient(folder)
                assert len(api.client.request_counts) in (3, 4)
                threads=api.client.load_stage('mixed_'+phase,threads)
                print('Starting',phase,len(jobs),'profiles',threads,'workers',flush=True)
            with patch.object(ev.exclusion_policy,'exclusion_writer',observer):
                with ThreadPoolExecutor(max_workers=threads) as workers:
                    results=dict(zip(order,workers.map(lambda i:collect(jobs[i][0],api),order)))
            return [tie.attach(results[j],gold) for j,(_,gold) in enumerate(jobs)]
        if phase=='pilot':
            rows=execute(data[:8],live)
        else:
            pilot=json.loads((folder/'pilot.json').read_bytes())
            assert pilot['grid']==KEY and enough(pilot['rows'])
            first=execute(data[:8],False)
            assert first==pilot['rows']
            rows=first+execute(data[8:],live)
        out=folder/(phase+'.json')
        rec=dict(writer=ev.WRITER,grid=KEY,rows=rows)
        if out.exists() or not live:
            assert json.loads(out.read_bytes())==rec
        else:
            temp=out.with_suffix('.new')
            temp.write_text(json.dumps(rec,indent=1)+'\n',encoding='utf8')
            temp.replace(out)
        print('Valid choices',len(rows),{k:sum(r['arms'][k]['choice'] is not None for r in rows) for k in ARMS})
        if live: report(folder/'timings.jsonl')
        if phase=='pilot':
            print('Expand by coverage only:',enough(rows))
            assert enough(rows)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('phase',choices=['check','pilot','main'])
    p.add_argument('folder',type=Path,nargs='?')
    p.add_argument('--live',action='store_true')
    run(**vars(p.parse_args()))
