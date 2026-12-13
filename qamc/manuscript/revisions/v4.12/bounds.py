"""Bounds over all assignments consistent with the published margins."""
import json
from fractions import Fraction as F
from pathlib import Path
from collections import Counter

def bounds(data,weight,which):
    result=[]
    for lower in [True, False]:
        value=F(0)
        for b in data:
            def score(pair):
                a,d=pair
                assert a in (0,1) and d in (0,1,None)
                return a-(int(lower) if d is None else d)
            if which=='systems':
                unknown=[]
                for mix,route,n,pair in b['obs']:
                    w=weight(mix,route,n)
                    if pair is None: unknown.append(w)
                    else: value+=w*score(pair)
                diffs=[score(pair) for pair in b['left']]
            else:
                unknown=[weight(mix,route,n) for mix,route,n,pair in b['obs']]
                diffs=[dict(joint=a+b,veto=a,projection=b)[which] for a,b in b['switches']]
            assert len(unknown)==len(diffs)
            value+=sum(w*d for w,d in zip(sorted(unknown),sorted(diffs,reverse=lower)))
        result.append(float(value))
    return result

def results(path):
    data=json.loads(path.read_bytes())
    assert {b['t'] for b in data}=={'exp','imp'}
    allrows=[x for b in data for x in b['obs']]
    assert len(allrows)==300 and sum(x[-1] is not None for x in allrows)==100
    assert Counter(x[2] for x in allrows)=={2:4,4:56,6:96,8:144}
    assert sum(F(1,x[2]) for x in allrows)==50
    assert all(len(b['switches'])==len(b['obs']) for b in data)
    assert all(not a*b for g in data for a,b in g['switches'])
    weights=dict(all=lambda m,r,n:1, reader=lambda m,r,n:int(r=='IPE'),
        skip_shared=lambda m,r,n:int(r!='Writer'),
        mixed=lambda m,r,n:m, mixed_read=lambda m,r,n:m*int(r=='IPE'),
        mixed_skip_shared=lambda m,r,n:m*int(r!='Writer'),
        equal_question=lambda m,r,n:F(2,n))
    output={}
    for key,ww in weights.items():
        rec={'weight':int(sum(ww(*x[:3]) for x in allrows))}
        for which in ('systems','joint','veto','projection') if key in ('all','equal_question') else ['systems']:
            rec[which]=bounds(data,ww,which)
        output[key]=rec
    return output

if __name__=='__main__':
    print(results(Path(__file__).with_name('strata.json')))
