from pathlib import Path
from collections import Counter
import json,sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'tie_choice_v1'), str(HERE.parent/'profile_switch_v1')]
import menus, evaluate as ev

def cases(cache):
    records=menus.verify()
    frozen=json.loads((HERE.parent/'tie_choice_v1/tie_full.json').read_bytes())['rows']
    old=ev.Transport(cache,True)
    jobs=[]
    for ((task,src),gold),r in zip(records,frozen):
        c=ev.core
        assert menus.digest([task,src])==r['public']
        iw=c.text_request(ev.PROMPTS['IPE'],c.public(task,src).payload())
        rank=c.rankings(c.public(task,src),c.parse_object(old.wire(iw)))
        roles=''.join(rank[s['memory_id']][0] for s in src)
        assert r['arms']['prior']['visible']==[s['memory_id'] for s in src if rank[s['memory_id']][0]=='C']
        plan=c.task_plan(old.wire(c.text_request(ev.PROMPTS['plan'],{'task':task},cap=4096)))
        assert menus.digest(plan)==r['plan']
        keep=[s for t,s in zip(roles,src) if t in 'BC']
        wire=ev.controlled(task,plan,(keep,{}))
        args={k:v for k,v in wire.items() if k not in ('stream','stream_options')}
        args['model']=ev.WRITER
        req=menus.digest(args)
        match=[k for k,a in r['arms'].items() if a['request']==req]
        jobs.append((wire,gold,dict(public=r['public'],prior=roles,visible=[s['memory_id'] for s in keep],request=req,shared=match)))
    assert len(jobs)==16
    return jobs

def run(cache,out,live=False):
    from concurrent.futures import ThreadPoolExecutor
    from pace import MeasuredClient
    base=ev.Transport(cache,True)
    jobs=cases(cache)
    assert sum(not j['shared'] for _,_,j in jobs)==11
    new=ev.Transport(out,True)
    if live:
        new.client=MeasuredClient(out)
        new.client.load_stage('tie_support',11)
    def collect(job):
        wire,gold,record=job
        api=base if record['shared'] else new
        a=api.wire(wire)
        record.update(answer=menus.digest(a) if a else None,choice=menus.choose(a))
        return record
    with ThreadPoolExecutor(max_workers=11) as pool:
        results=list(pool.map(collect,jobs))
    ev.save(out/'tie_both.json',results)
    print('records',len(results),'new attempts',len(list(new.root.glob('*.json'))))
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser()
    a.add_argument('cache',type=Path)
    a.add_argument('out',type=Path)
    a.add_argument('--live',action='store_true')
    run(**vars(a.parse_args()))
