"""Reproduce the eligible task comparison and paired track effects."""
from pathlib import Path
from decimal import Decimal as D
import json
import numpy as np
from persist_two import classify,table

HERE=Path(__file__).resolve().parent
NAMES=('CD','SYC','Strict BU')
TRACKS=('cross_domain','sycophancy','beneficial_memory_usage')
METHODS=('MEMGATE','MEMADAPTER','QAMC')


def report(root=HERE):
    data=json.loads((root/'expanded_draws.json').read_bytes())
    assert len(data)==199 and len({r[0] for r in data})==130
    before=[];after=[];pair=[]
    for g,t,old,supp in data:
        assert len(old)==len(supp)==3
        merged=[]
        for a,b in zip(old,supp):
            assert len(a)==len(b)==(1 if t==TRACKS[2] else 3)
            assert all(x is None or y is None for x,y in zip(a,b))
            merged.append([x if x is not None else y for x,y in zip(a,b)])
        name=NAMES[TRACKS.index(t)]
        for out,draws in [(before,old),(after,merged)]:
            flags=[classify(a,name) for a in draws]
            if None not in flags:
                out.append([g,t,*flags])
        pair.append([t,merged[2],merged[0]])
    assert len(before)==128
    assert [sum(x is not None for r in data for x in r[2][i]) for i in range(3)]==[427,339,430]
    supplement=[sum(x is not None for r in data for x in r[3][i]) for i in range(3)]
    assert supplement==[14,102,11] and len(after)==199
    den=[sum(r[1]==t for r in after) for t in TRACKS]
    scores=[[sum(r[2+i] for r in after if r[1]==t) for t in TRACKS] for i in range(3)]
    cells=[]
    for record in scores:
        rates=[D(100)*n/k for n,k in zip(record,den)]
        cells.append([f'{v:.1f}' for v in rates+[sum(rates)/3]])
    assert den==[71,50,78]
    assert [sum(r[2+k] for r in before if r[1]==t) for k in range(3) for t in TRACKS]==[44,28,32,42,16,52,44,23,49]
    assert sum((b[1][0] or a[1][0])>=2 for g,t,a,b in data if t==TRACKS[2])==78
    weights=np.random.default_rng(82461).multinomial(130,np.full(130,1/130),size=10000)
    trials=[]
    for t in TRACKS:
        obs=np.zeros((130,4))
        for g,u,*hits in after:
            if t==u:obs[g]+=np.array([1,*hits])
        draw=weights@obs
        trials.append(100*(draw[:,3]-draw[:,1])/draw[:,0])
    delta=np.mean(trials,axis=0)
    bu=np.zeros((130,2))
    for (g,_,*other),(t,q,m) in zip(data,pair):
        if t==TRACKS[2]:
            assert q[0] is not None and m[0] is not None
            bu[g]+=np.array([1,int(q[0]==3)-int(m[0]==3)])
    z=weights@bu
    ci=lambda a:[round(x,2) for x in np.percentile(a,[2.5,97.5])]
    return cells,list(table(pair)),ci(delta),ci(100*z[:,1]/z[:,0]),den,scores


if __name__=='__main__':print(report())
