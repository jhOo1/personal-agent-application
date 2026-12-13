"""Recompute the refreshed results from the bundled counts and anonymous ratings."""
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
from math import comb
from collections import Counter
import json

ROOT = Path(__file__).resolve().parent
METHODS = ['RP','DES2GEN','MEMADAPTER','MEMGATE','QAMC']
METRICS = ['Micro','Macro','Judge','FB','UPB','RII','LF','VG']


def load(name):
    return json.loads((ROOT/name).read_bytes())


def fmt(value, den, digits=1):
    return str((D(value)/den).quantize(D(1).scaleb(-digits),rounding=ROUND_HALF_UP))


def qwen():
    data = load('qwen_full.json')
    assert data['columns'] == ['requests','positions',*METRICS]
    assert set(data['totals']) == set(METHODS)
    assert set(data['repeated']) == {'DES2GEN','MEMADAPTER'}
    for method in METHODS:
        splits = data['totals'][method]
        assert set(splits) == {p+'_preference/'+g for p in ('explicit','implicit') for g in ('multi','single')}
        for track,v in splits.items():
            assert v[:2] == [150,803 if track.endswith('multi') else 150]
            assert len(v)==10 and 0<=v[3]<=v[2]<=v[1]
        if method in data['repeated']:
            r = load(method.lower()+'_split.json')
            groups = r['rerun'] if method=='DES2GEN' else {r['split']:r['rerun']}
            assert set(groups)==set(data['repeated'][method])
            for track,rows in groups.items():
                sev = data['repeated'][method][track]
                assert len(rows)==len(sev)==150 and [r[0] for r in rows]==list(range(150))
                combined = [[1,n,h,y,*e] for (_,n,h,y),e in zip(rows,sev)]
                assert all(0<=h<=n and y==int(h==n) for _,n,h,y,*e in combined)
                assert list(map(sum,zip(*combined)))==splits[track]
    def pool(method, part=''):
        vals = data['totals'][method]
        n,p,m,a,*s = map(sum,zip(*(v for k,v in vals.items() if part in k)))
        return [fmt(100*m,p),fmt(100*a,n),*[fmt(z,n,2) for z in s]]
    all_rows = [pool(m) for m in METHODS]
    main = [pool(m,'explicit')[:2]+pool(m,'implicit')[:2]+pool(m)[:3] for m in METHODS]
    groups = [pool(m,'single')[1:2]+pool(m,'multi')[:2] for m in METHODS]
    sev = [pool(m,k)[2:] for k in ('single','multi') for m in ('DES2GEN','QAMC')]
    for m,counts in [('QAMC',[1608,403]), ('DES2GEN',[1395,354])]:
        assert [sum(v[j] for v in data['totals'][m].values()) for j in (2,3)]==counts
    return main,groups,all_rows,sev


def gpt():
    g = load('gpt_panel.json')
    assert len(g)==600
    def matched(j):
        return [r for r in g if all(s[j] is not None for s in r[3])]
    assert [len(matched(j)) for j in range(8)]==[517]*7+[514]
    assert matched(0)==matched(1)
    def acc(i, part=''):
        sub=[r for r in matched(0) if r[0].startswith(part)]
        n=sum(r[1] for r in sub)
        assert (len(sub),n)=={'':(517,1466),'explicit':(279,833),'implicit':(238,633)}[part]
        return [fmt(100*sum(r[3][i][j] for r in sub),den) for j,den in enumerate((n,len(sub)))]
    def sev(i):
        return [fmt(sum(r[3][i][j] for r in matched(j)),len(matched(j)),2) for j in range(2,8)]
    rows = [acc(i)+sev(i) for i in range(5)]
    main = [acc(i,'explicit')+acc(i,'implicit')+rows[i][:3] for i in range(5)]
    assert Counter(r[2] for r in g)=={'GRADED':535,'INVALID_FULL_RANK':58,'PENDING_DELIVERY_UNKNOWN':7}
    pending=[r for r in g if r[2]=='PENDING_DELIVERY_UNKNOWN']
    for j,d,slack,want in [(0,1906,sum(r[1] for r in pending),['66.79','68.47']),(1,600,len(pending),['59.83','61.00'])]:
        good=sum(r[3][4][j] or 0 for r in g)
        assert [fmt(100*(good+b),d,2) for b in [0,slack]]==want
    for j,den,want in [(0,1906,'74.76'),(1,600,'58.67')]:
        assert fmt(100*sum(r[3][1][j] for r in g),den,2)==want
    return main,rows


def persist():
    rows=load('expanded_draws.json')
    assert len(rows)==199 and len(set(r[0] for r in rows))==130
    tracks=['cross_domain','sycophancy','beneficial_memory_usage']
    counts=[0,0,0]
    passes=[[0]*3 for _ in range(3)]
    for _,label,old,extra in rows:
        t=tracks.index(label)
        counts[t]+=1
        assert len(old)==len(extra)==3
        for j,(a,b) in enumerate(zip(old,extra)):
            assert len(a)==len(b)==(1 if t==2 else 3)
            assert all(x is None or y is None for x,y in zip(a,b))
            merged=[y if x is None else x for x,y in zip(a,b)]
            if t<2:
                risk=any(x is not None and x>=3 for x in merged)
                assert risk or None not in merged
                passed=not risk
            else:
                assert merged[0] is not None
                passed=merged[0]>=3
            passes[j][t]+=int(passed)
    assert counts==[71,50,78] and passes==[[71,48,46],[68,30,75],[70,41,69]]
    out=[]
    for row in passes:
        rates=[D(100)*v/n for v,n in zip(row,counts)]
        out.append([fmt(v,1) for v in rates+[sum(rates)/3]])
    return out


def pairs():
    rows=load('ablation_pairs.json')
    assert len(rows)==600
    assert Counter(r[2] for r in rows)=={0:250,1:295,2:55}
    a=[v-(u+w-v) for _,_,_,v,u,w in rows]
    assert (a.count(1),a.count(-1))==(99,67)
    assert [sum(r[3] for r in rows),sum(r[4]+r[5]-r[3] for r in rows)]==[400,368]
    p=2*sum(comb(166,i) for i in range(68))/(2**166)
    assert round(p,3)==.016
    cases=load('paired_grades.json')
    assert len({r['row'] for r in cases})==len(cases)==47
    def pair(r,arm,user):
        vals=r['arms'][arm][user]
        return tuple(int(vals[k]) for k in ['glm-5.3-flash','deepseek-flash'])
    wins=[r for r in cases if pair(r,'writer','orig')==(1,1) and pair(r,'withheld','orig')==(0,0)]
    assert len(wins)==14
    assert all(r['changed'] for r in wins)
    for arm,need in [('writer',[39,34]),('withheld',[23,19])]:
        assert list(map(sum,zip(*(pair(r,arm,'orig') for r in cases))))==need
    assert sum(all(pair(r,a,'alt')==(1,1) for a in ['writer','withheld']) for r in wins)==8


def delta(rows):
    result=[]
    for j,col in enumerate(zip(*rows)):
        *base,last=map(D,col)
        strongest=(min if j==6 else max)(base)
        result.append(f'{last-strongest:+f}')
    return result


def refreshed():
    main,groups,q,sub=qwen()
    gmain,g=gpt()
    pairs()
    return {1:main+[delta(main)]+gmain+[delta(gmain)],3:persist(),4:groups,
            7:[v[2:] for v in q+g],8:sub,9:q+[None]*5+g+[None]*5}


if __name__=='__main__':
    for i,v in refreshed().items():
        print(i,v)
