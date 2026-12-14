"""Match each original question's writer budget with repeats of its Empty request."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import time

from collect import HERE, ev, JUDGES, NAMES, MeasuredClient, single_owner
from leading_line import recover
from repeat import replay, arguments
from verify_inputs import normalized

BUDGET = (6,7,8,5,8,7,6,5,5,8,5,6,7,4,5,9,6,7,8,4,7,7,9,7)


def retrieve(archive, orig):
    """Pin the text and parameters of each original request from saved receipts."""
    assert ev.WRITER == 'qwen3.8-flash-next' and list(JUDGES)==['glm-5.3-flash','deepseek-flash']
    rows,_,base,grades = replay(archive, orig)
    known = json.loads((HERE/'advice_inputs.json').read_bytes())['questions']
    old = ev.Transport(orig, True)
    wires = []
    ids = set()
    for i,n in enumerate(BUDGET):
        k = i*2
        assert n == len({v for p in known[i]['profiles'] for v in p['request'].values() if v is not None})
        assert n == len({base[t,a] for t in (k,k+1) for a in NAMES if base[t,a]})
        task = ev.public(rows[k])[0]
        w = ev.controlled(task,ev.task_plan(rows[k],old),([],{}))
        body = json.loads(w['messages'][1]['content'])
        assert w['temperature']==0 and not body['history'] and not body['uses']
        assert old.wire(w) == base[k,'empty'] == base[k+1,'empty']
        ids.add(ev.digest(normalized(w)))
        wires.append(w)
    assert len(wires)==len(ids)==24 and sum(BUDGET)==156
    return rows,wires,base,grades


def pooled(client, stage, jobs, method):
    jobs = sorted(jobs,key=lambda t:ev.digest([stage,t]))
    if not jobs:
        return {}
    workers = min(len(jobs), client.max_workers if client else 45)
    if client:
        workers = client.load_stage(stage,workers)
    print(stage, 'jobs',len(jobs),'workers',workers,flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(zip(jobs,pool.map(method,jobs)))


def gather(previous,folder,api,indices):
    rows,wires,base,grades = previous
    def write(job):
        i,j = job
        sub = folder/f'q{i:02d}-empty-{j:02d}'
        if api.client is None:
            assert (sub/'calls').is_dir()
        local = ev.Transport(sub,True)
        local.client = api.client
        return local.wire(wires[i])

    extra = pooled(api.client,'write-empty',[(i,j) for i in indices for j in range(1,BUDGET[i])],write)
    texts = {}
    draws = {}
    jobs = []
    for i in indices:
        ordered = [base[2*i,'empty']]+[extra[i,j] for j in range(1,BUDGET[i])]
        texts[i] = list(dict.fromkeys(t for t in ordered if t))
        draws[i] = [texts[i].index(t) if t else None for t in ordered]
        assert draws[i][0]==0
        jobs.extend((k,t,g) for t in texts[i] for k in (2*i,2*i+1) for g in range(2)
                    if (k,t,g) not in grades)
    def grade(job):
        k,t,g = job
        return recover(api.call(arguments(rows[k],t,JUDGES[g])))
    new = pooled(api.client,'grade-empty',jobs,grade)
    grades.update(new)
    ledger=[]
    for i in indices:
        score = [[[grades[k,t,g] for k in (2*i,2*i+1)] for g in range(2)] for t in texts[i]]
        ledger.append(dict(draws=draws[i],scores=score))
    coverage = [(sum(v is not None for (_,_,g),v in new.items() if g==j),
                 sum(g==j for _,_,g in new)) for j in range(2)]
    missing = sum(not v for v in extra.values())
    print('Block',len(ledger),'extra',len(extra),'missing',missing,'distinct',sum(map(len,texts.values())),
          'new grades',coverage,flush=True)
    return ledger, not missing and all(a>=.9*b for a,b in coverage)


def run(archive,orig,folder,live):
    previous=retrieve(archive,orig)
    print('Verified 156 original writer inputs, adding 132 Empty draws for the matched control.',flush=True)
    if folder is None:
        assert not live
        return
    folder=folder.resolve()
    assert folder.parent==orig.resolve().parent and folder.name=='paired_empty_v1'
    assert not folder.is_relative_to(HERE.parents[3])
    if live:
        folder.mkdir(exist_ok=True)
    assert folder.is_dir()
    with single_owner(folder):
        registration=dict(budgets=list(BUDGET),model=ev.WRITER,grader=JUDGES,
                          requests=[ev.digest(normalized(w)) for w in previous[1]])
        if not live:
            assert (folder/'scores.json').exists()
        ev.save(folder/'registration.json',registration)
        api=ev.Transport(folder,True)
        if live:
            b=folder.parent/'benchpres-full-qwen'
            state=b/'receipts/status.json'
            assert (b/'PAUSE').is_file() and json.loads(state.read_bytes())['state'] in ('paused','stopped','incomplete')
            assert time.time()-max(state.stat().st_mtime,(b/'receipts/timings.jsonl').stat().st_mtime)>=65
            api.client=MeasuredClient(folder)
            assert len(api.client.request_counts) in (3, 4)
        pilot,good=gather(previous,folder,api,range(4))
        ev.save(folder/'pilot.json',pilot)
        if not good:
            raise RuntimeError('Insufficient usable returns in the predeclared first block')
        remainder,_=gather(previous,folder,api,range(4,24))
        result=pilot+remainder
        assert sum(len(q['draws']) for q in result)==156
        ev.save(folder/'scores.json',result)
        print('Verified all 24 paired observations',flush=True)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('archive',type=Path)
    cli.add_argument('orig',type=Path)
    cli.add_argument('folder',type=Path,nargs='?')
    cli.add_argument('--live',action='store_true')
    run(**vars(cli.parse_args()))
