"""Summarize the same writer under crossed record and instruction restrictions."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
CONDITIONS = ('original','uses','records','joint','bare')


def read(folder=HERE):
    def load(name):
        path=folder/name
        return json.loads((path if path.exists() else HERE/name).read_bytes())
    data=load('cross.json')
    assert len(data)==13 and data[:3]==load('cross_pilot.json')
    traces=[r for r in load('projection_trace.json') if r['trigger']]
    table={(r['id'],r['role']):r for r in load('prior_full.json')}
    old={(r['id'],r['role']):r for r in load('full.json')}
    assert len(traces)==len(data) and Counter(r['role'] for r in data)=={'C':7,'D':6}
    ok=[]
    for t,r in zip(traces,data):
        key=(r['id'],r['role'])
        a=r['arms']
        assert set(a)==set(CONDITIONS)
        assert (t['id'],t['role'],t['labels'])==(*key,r['labels'])
        assert t['prior_equal'] and t['post_ids']==t['prior_ids']
        assert t['post_ids']==['M'+str(t['labels'].index('C'))]
        r['removed']=[i for i,c in enumerate(t['labels']) if c=='A'
                      and 'M'+str(i) in t['pre_ids'] and 'M'+str(i) not in t['post_ids']]
        ref=dict(joint=table[key]['arms']['compiled'],bare=table[key]['arms']['prior'])
        if r['role']=='C':
            ref['original']=old[key]['arms']['off']
            assert ref['original']['packet']==t['pre_hash']
        assert ref['joint']['packet']==t['post_hash']
        for k in ref:
            assert a[k]=={field:ref[k][field] for field in ('sha',*JUDGES)}
        for v in a.values():
            for j in JUDGES:
                u=v[j]['use']
                assert u is None or len(u)==4 and set(u)<=set('01')
                assert v[j]['suitable'] in (None,'0','1')
        ok.append(all(a[k][j][h] for k in a if k not in ref
                      for j in JUDGES for h in ('use','suitable')))
    assert sum(ok[:3])>=2
    return data


def score(r,v):
    flags=v['use']
    result=dict(suitable=int(v['suitable']) if v['suitable'] else None)
    if not flags:
        return dict(result,removed=None,whole=None,drive=None,support=None)
    roles=r['labels']
    desired=''.join('0' if c=='A' else '1' for c in roles)
    return dict(result,removed=sum(int(flags[i]) for i in r['removed']),
                whole=int(flags==desired),drive=int(flags[roles.index('C')]),
                support=int(flags[roles.index('B')]) if 'B' in roles else None)


def panel(rows,j):
    metrics={k:[score(r,r['arms'][k][j]) for r in rows] for k in CONDITIONS}
    def calc(k):
        v=metrics[k]
        out={}
        for field in ('removed','whole','drive','support','suitable'):
            valid=[(r,f[field]) for r,f in zip(rows,v) if f[field] is not None]
            d=sum(len(r['removed']) for r,x in valid) if field=='removed' else len(valid)
            out[field]=(sum(x for r,x in valid),d)
        return out
    def pairs(control,test):
        out={}
        for name in ('removed','whole','suitable'):
            deltas=[(1 if name=='removed' else -1)*(a[name]-b[name])
                    for a,b in zip(metrics[control],metrics[test])
                    if a[name] is not None and b[name] is not None]
            out[name]=(sum(d>0 for d in deltas),sum(d<0 for d in deltas),len(deltas),sum(deltas))
        return out
    effects={(c,t):pairs(c,t) for c,t in [('records','joint'),('original','uses'),
              ('original','joint'),('bare','joint'),('original','records'),('uses','joint')]}
    return {k:calc(k) for k in CONDITIONS},effects


if __name__=='__main__':
    import sys
    data=read(Path(sys.argv[1]) if len(sys.argv)>1 else HERE)
    for rows in (data,[r for r in data if r['id']!=147]):
        print('Profiles',len(rows),'Questions',len(set(r['id'] for r in rows)))
        for j in JUDGES:
            counts,effects=panel(rows,j)
            print(j)
            for k,v in counts.items():
                print(k,*['%s %d/%d'%(key,*val) for key,val in v.items()])
            for contrast,v in effects.items():
                print('->'.join(contrast),'wins/losses, valid pairs and net',v)
