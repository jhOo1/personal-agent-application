"""Replicate a complete, prespecified RPEval split with a private replay journal."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'bench_completion'))
import fill
import rpe

LIMITS = dict(MemInduction=24576, MemReflection=16384, MemGeneration=24576,
              Figure14Judge=16384, JudgeField=16384)
FIELDS = ('Micro','Macro','Judge','FB','UPB','RII','LF','VG')


def collect(folder, api, label, i, row, generator, grader):
    trace = []
    entry = dict(method=label, index=i, task=fill.sha(row), model=fill.ACTIVE,
                 positions=len(row['persona']) if isinstance(row['persona'],list) else 1)
    def ask(stage, wire, attempt=0):
        limit=LIMITS[stage]
        while True:
            request=dict(wire, max_tokens=limit)
            trace.append((stage,attempt,fill.sha(request)))
            try:
                return api.ask('split-%d'%attempt,stage,request)
            except fill.Interrupted as err:
                if not str(err).startswith('Truncated') or limit==32768:
                    raise
                limit=32768
    scores=dict.fromkeys(FIELDS)
    try:
        answer=generator(row,ask)
        entry['answer_sha256']=fill.sha(answer)
        for n in range(2):
            result=grader(row,answer,lambda stage,wire:ask(stage,wire,n))
            if scores['Micro'] is None and result['Micro'] is not None:
                scores.update(Micro=result['Micro'],Macro=result['Macro'])
            for f in FIELDS[2:]:
                if scores[f] is None:
                    scores[f]=result[f]
            if None not in scores.values():
                break
        entry['status']='graded' if scores['Micro'] is not None else 'invalid_grade'
    except (ValueError, TypeError, KeyError) as err:
        entry['status']='invalid_'+trace[-1][0]+'_'+type(err).__name__
    except fill.Interrupted as err:
        if str(err)=='cooldown':
            raise RuntimeError('Transport suspended')
        entry['status']=str(err)
    entry.update(scores=scores,trace=trace)
    p=folder/f'{i:03}.json'
    if p.exists() and json.loads(p.read_bytes())!=json.loads(json.dumps(entry)):
        raise RuntimeError(f'Replay mismatch on {i}')
    if api.api and not p.exists():
        fill.save(p,entry)
    return entry


def adapter_writer(bridge,raw,ask):
    task=rpe.public_task(raw)
    previous=None
    for stage,title in enumerate(('MemInduction','MemReflection','MemGeneration'),1):
        tag=f'Stage{stage}'
        wire=bridge.request(task,tag,previous)
        for retry in range(2):
            answer=ask(title,wire,retry)
            if stage==3:
                return answer.strip()
            try:
                previous=bridge.parse(task,tag,answer)
                break
            except (ValueError, TypeError, KeyError):
                if retry:
                    raise


def run(root,output,live):
    rows=rpe._rows(root.parent/'rp.zip')
    bridge=fill.bridges(root)[0]
    label='memadapter_implicit_multi'
    folder=output/label
    def gen(row,ask):
        return adapter_writer(bridge,row,ask)
    def grade(row,answer,ask):
        return rpe.grade_figure14(row,answer,root/'mgen_evaluator.tex',ask)
    execute(folder,output,live,label,rows,gen,grade)


def execute(folder,output,live,label,rows,gen,grade):
    if live:
        folder.mkdir(parents=True,exist_ok=True)
    api=fill.Journal(output,live)
    api.resume=True
    results={}
    for ids in [range(8),range(8,150)]:
        stage=label+('_pilot' if ids.start==0 else '_full')
        workers=api.api.load_stage(stage,api.api.max_workers) if live else 4
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures=[pool.submit(collect,folder,api,label,i,rows[i],gen,grade) for i in ids]
            try:
                for f in as_completed(futures):
                    record=f.result()
                    results[record['index']]=record
                    if len(results)%10==0 or len(results)==8:
                        print(stage,len(results),Counter(r['status'] for r in results.values()),
                              api.api.request_counts if live else 'offline',flush=True)
            except BaseException:
                for f in futures:
                    f.cancel()
                raise
        if sum(v['status']=='graded' for v in results.values())<6:
            raise RuntimeError('Insufficient coverage in pilot')
    assert set(results)==set(range(150))
    for f in FIELDS:
        ok=[v for v in results.values() if v['scores'][f] is not None]
        print(f,len(ok),sum(r['scores'][f] for r in ok),sum(r['positions'] if f=='Micro' else 1 for r in ok))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('root',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--live',action='store_true')
    run(**vars(ap.parse_args()))
