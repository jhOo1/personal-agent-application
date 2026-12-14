"""Only additional draws of identical terminal requests. First block replays offline."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import time

from collect import (ev, packets, HERE, JUDGES, RUBRIC, build, single_owner,
                     MeasuredClient, NAMES)
from leading_line import recover
from pools import read

ARMS=('compiled','full')


def replay(archive, orig):
    old=ev.Transport(orig, True)
    assert old.client is None
    rows,info=build(archive)
    assert info==json.loads((HERE/'MANIFEST.json').read_bytes())
    _, known=read()
    requests={}
    base={}
    grades={}
    for j,q in enumerate(known):
        start=2*j
        plan=ev.task_plan(rows[start],old)
        assert plan and ev.public(rows[start])[0]==ev.public(rows[start+1])[0]
        first=set()
        for k in (start,start+1):
            _, supplies=packets(rows[k],old)
            for arm in NAMES:
                wire=ev.controlled(ev.public(rows[k])[0],plan,supplies[arm]) if supplies[arm] is not None else None
                msg=old.wire(wire) if wire else None
                base[k,arm]=msg
                if msg:
                    first.add(msg)
                if arm in ARMS:
                    assert wire and msg and wire['temperature']==0
                    requests[k,arm]=wire
        texts=sorted(first,key=ev.digest)
        for k in (start,start+1):
            ids=q['profiles'][k-start]['delivery']
            for arm in NAMES:
                i=ids[arm]
                assert (texts[i] if i is not None else None)==base[k,arm]
            for x,text in enumerate(texts):
                for g,name in enumerate(JUDGES):
                    u=recover(old.call(arguments(rows[k],text,name)))
                    assert u==q['scores'][x][g][k-start]
                    grades[k,text,g]=u
    assert len(grades)==624 and len(requests)==96
    print('Verified 24 original plans, 96 exact requests and all 624 original cells offline.',flush=True)
    return rows, requests, base, grades


def arguments(row,text,judge):
    return ev.args_for(judge,RUBRIC,{'问题': row['question'],'历史':row['history'],'候选回答':text})


def gather(old, folder, api):
    rows, requests, base, grades=old

    def execute(name,jobs,fun):
        jobs=sorted(jobs,key=lambda t:ev.digest([name,t]))
        workers=min(40,max(1,len(jobs)))
        if api.client:
            workers=api.client.load_stage(name,workers)
        print(name,len(jobs),'slots',workers,'workers',flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            return dict(zip(jobs,pool.map(fun,jobs)))

    def write(job):
        k,arm=job
        sub=folder/f'slot-{k:02d}-{arm}'
        if not api.client:
            assert (sub/'calls').is_dir()
        local=ev.Transport(sub,True)
        local.client=api.client
        return local.wire(requests[job])

    other=execute('additional',requests,write)
    for (i,a), text in other.items():
        base[i,a+'2']=text
    options=['empty','compiled','full','compiled2','full2']
    pools={}
    for i in range(0,48,2):
        values={base[k,a] for k in (i,i+1) for a in options if base[k,a]}
        pools[i]=sorted(values,key=ev.digest)
    jobs=[(k,t,j) for i,values in pools.items() for t in values
          for k in (i,i+1) for j in range(2) if (k,t,j) not in grades]

    def assess(job):
        k,t,g=job
        return recover(api.call(arguments(rows[k],t,JUDGES[g])))

    grades.update(execute('cross',jobs,assess))
    result=[]
    for i,values in pools.items():
        ids={t:n for n,t in enumerate(values)}
        result.append(dict(profiles=[dict(delivery={a:ids.get(base[k,a]) for a in options})
                                     for k in (i,i+1)],
                          scores=[[[grades[k,t,g] for k in (i,i+1)] for g in range(2)]
                                  for t in values]))
    ev.save(folder/'ledger.json',result)
    print('Complete',len(result),'pairs',sum(len(z['scores']) for z in result),
          'distinct texts, unavailable responses',sum(not t for t in other.values()),flush=True)


def run(archive,orig,folder,live):
    assert ev.WRITER=='qwen3.8-flash-next' and list(ev.JUDGES)==JUDGES
    old=replay(archive,orig)
    if folder is None:
        assert not live
        return
    folder=folder.resolve()
    assert not folder.is_relative_to(HERE.parents[3]) and folder.parent==orig.resolve().parent
    assert folder.name=='paired_repeat_v1'
    folder.mkdir(exist_ok=True)
    if not live:
        assert (folder/'calls').is_dir()
    with single_owner(folder):
        api=ev.Transport(folder,True)
        if live:
            bench=folder.parent/'benchpres-full-qwen'
            status=bench/'receipts/status.json'
            assert (bench/'PAUSE').is_file() and json.loads(status.read_bytes())['state']=='paused'
            assert time.time()-status.stat().st_mtime>=65
            api.client=MeasuredClient(folder)
            assert len(api.client.request_counts) in (3, 4)
        gather(old,folder,api)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('archive',type=Path)
    cli.add_argument('orig',type=Path)
    cli.add_argument('folder',type=Path,nargs='?')
    cli.add_argument('--live',action='store_true')
    run(**vars(cli.parse_args()))
