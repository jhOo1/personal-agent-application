import json,sys,zipfile,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bench_completion import rpe
from paired_advice_v1.run import entry_render
from qamc.pa.core import rpeval_public
rows,arms,indexed=rpe._coverage()
z=zipfile.ZipFile(sys.argv[1])
g={t:json.loads(z.read(f'RPEval-{rpe.REVISION}/benchmark_dataset/{t}_testset.json')) for t in set(s['track'] for s in rows) if t.endswith('/multi')}
def route(t,r):
    s=rpeval_public(r,'',implicit=t.startswith('implicit'))
    task=dict(query=r['question'],current_context='',facts=[])
    sources=[dict(memory_id=f'M{x}',text=m.text) for x,m in enumerate(s.memories)]
    class First(Exception):pass
    def stop(stage,wire):
        raise First(stage)
    try:entry_render.generate(task,sources,stop)
    except First as e: return str(e)
    raise ValueError('Missing route')
from qamc.common import sha
groups=collections.Counter(r['question'] for group in g.values() for r in group)
assert len(groups)==50 and sum(groups.values())==300
comp=json.loads((rpe.BASE/'rpeval_qwen_release_components_v1/SCORES.json').read_bytes())
def score(row):
    a=row['scores']
    b=(a[2] or {}).get('Macro')
    return [a[0]['Macro'], b]
def contrast(row):
    on=row['scores']['QAMC']['Macro']
    changes=[]
    for k in ('ALLOW_READER_DENIAL','WITHOUT_PROJECTION'):
        value=on-row['scores'][k]['Macro']
        if not row['changed'][k]: assert not value
        changes.append(value)
    assert sum(row['changed'].values())<=1
    return changes
def extract():
    out=[]
    for t,L in sorted(g.items()):
        for m in sorted({len(r['intent_type']) for r in L}):
            scores=[score(v) for v in rows if v['track']==t and v['positions']==m]
            remaining=collections.Counter(sha(v) for v in rows if v['track']==t and v['positions']==m)
            delta=[contrast(v) for v in comp if v['track']==t and v['positions']==m]
            assert len(scores)==len(delta)==sum(len(r['intent_type'])==m for r in L)
            obs=[]
            for i,r in enumerate(L):
                if len(r['intent_type'])!=m: continue
                rt=route(t,r)
                w=indexed.get((t,i))
                if w:
                    assert w['positions']==m and remaining[sha(w)]>0
                    remaining[sha(w)]-=1
                    scores.remove(score(w))
                obs.append([int(set(r['intent_type'])!={'A'}),rt,groups[r['question']],score(w) if w else None])
            assert min(remaining.values())>=0
            out.append(dict(t=t[:3],m=m,obs=sorted(obs,key=sha),left=sorted(scores,key=sha),switches=sorted(delta)))
    return out
if __name__=='__main__':
    path=Path(__file__).resolve().parent/'strata.json'
    result=extract()
    if '--write' in sys.argv:
        path.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf8')
    assert json.loads(path.read_bytes())==result
    print('Verified split, width, route, frequency and indexed grades for 300 profiles.')
