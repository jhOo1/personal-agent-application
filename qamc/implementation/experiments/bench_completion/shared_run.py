"""One paced USTC pool for a final truncated writer and the crossed controls."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import sys
from threading import current_thread

import fill
import cross
from pace import MeasuredClient


def run(root,offline):
    inputs=root/'persist.jsonl'
    api=fill.Journal(root/'completion',False)
    api.resume=api.long=api.extend_gate=True
    api.last_stage='MemGateWriter'
    fresh=fill.Journal(root/'completion',False)
    fresh.resume=fresh.long=fresh.cap_final=True
    fresh.last_stage='Stage1'
    public=fill.cards(inputs)
    adapter,renderer=fill.bridges(root)
    keep=json.loads((root/'gate_keep.json').read_bytes())
    assert fill.sha256((root/'gate_keep.json').read_bytes()).hexdigest()=='17f28c015a422461a4ad9190fd5ddd4053951d281694f1e06ca2a60dd316fea3'
    jobs=[]
    for job in fill.build(inputs)['missing']:
        f=api.root/'{row_index:03d}-{method}-{slot}.resume.json'.format(**job)
        if job['method']=='MEMGATE' and f.is_file() and json.loads(f.read_bytes())['status'].startswith('Truncated'):
            jobs.append(job)
        elif job['method']=='MEMADAPTER' and f.is_file() and json.loads(f.read_bytes())['status']=='invalid_Stage1':
            jobs.append(job)
    targets=cross.build(root.parent/'rp.zip',root/'profile49')
    cache=root/'cross_test'
    if offline:
        print(len(jobs),'terminal or schema failures and',len(targets),'crossed profiles')
        return
    # Preserve spacing at the transition from the previous process.
    previous=[json.loads(line) for line in (api.root/'timings.jsonl').read_bytes().splitlines()]
    cache.mkdir(exist_ok=True)
    client=MeasuredClient(cache)
    client.rest_until(max(x['start'] for x in previous)+61)
    assert len(client.request_counts) in (3, 4)
    client.timeout=310
    api.api=fresh.api=client
    def finish(job):
        gate=job['method']=='MEMGATE'
        current_thread().pace_label='fill_last_gate' if gate else 'fill_schema'
        return fill.one(job,public[job['row_index']],api if gate else fresh,adapter,renderer,keep)
    # Submit the outstanding main-panel generation before the writer controls.
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending=[pool.submit(finish,x) for x in jobs]
        cross.run(targets,cache,False,client)
        for f in pending:
            result=f.result()
            print(result['method'],'follow-up',result['row_index'],result['slot'],result['status'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--offline',action='store_true')
    run(**vars(p.parse_args()))
