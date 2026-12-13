"""Recompute the refreshed results from the bundled counts and anonymous ratings."""
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
from math import comb
from collections import Counter
from random import Random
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
    groups = [pool(m,'explicit')[1:3]+pool(m,'implicit')[1:3] for m in METHODS]
    sev = [pool(m,k)[2:] for k in ('explicit','implicit') for m in ('DES2GEN','QAMC')]
    def solved(m,part):
        return sum(v[3] for k,v in data['totals'][m].items() if part in k)
    assert [solved('QAMC',k)-solved('DES2GEN',k)
            for k in ('explicit','implicit','multi','single')]==[34,15,76,-27]
    for m,counts in [('QAMC',[1608,403]), ('DES2GEN',[1395,354])]:
        assert [sum(v[j] for v in data['totals'][m].values()) for j in (2,3)]==counts
    return main,groups,all_rows,sev


def gpt():
    g = load('gpt_panel.json')
    assert len(g)==600
    status=load('gpt_status.json')
    assert len(status)==len(g)
    for row,st in zip(g,status):
        assert len(st)==5 and set(st)<=set('GIP') and row[2][0]==st[4]
        assert [v=='G' for v in st]==[s[1] is not None for s in row[3]]
    failed=[r for r in g if r[2]=='INVALID_FULL_RANK']
    assert (len(failed),sum(r[1] for r in failed),sum(r[1]>1 for r in failed))==(58,329,53)
    assert all(st[0]==st[3]=='I' for st in status if st[4]=='I')
    panel=(ROOT/'sections/03-results.tex').read_text(encoding='utf8').split('GPT-4.1, all 600 &')[1].split('\\bottomrule')[0]
    def cells(label):
        line=next(l for l in panel.splitlines() if l.startswith(label))
        return [s.replace('\\best{','').replace('}','').strip() for s in line.rstrip('\\').split('&')[1:]]
    assert cells('Graded')==['/'.join(str(col.count(v)) for v in 'GIP') for col in zip(*status)]
    for j,n,metric in [(0,1906,'Micro'),(1,600,'Macro')]:
        bounds=[]
        for m in range(5):
            earned=sum(r[3][m][j] or 0 for r in g)
            uncertain=sum((r[1] if j==0 else 1) for r,st in zip(g,status) if st[m]=='P')
            bounds.append('--'.join(fmt(v*100,n) for v in sorted({earned,earned+uncertain})))
        assert bounds==cells(metric)
    def matched(j):
        return [r for r in g if all(s[j] is not None for s in r[3])]
    assert [len(matched(j)) for j in range(8)]==[517]*7+[514]
    assert matched(0)==matched(1)
    def acc(i, part=''):
        sub=[r for r in matched(0) if r[0].startswith(part)]
        n=sum(r[1] for r in sub)
        assert (len(sub),n)=={'':(517,1466),'explicit':(279,833),'implicit':(238,633)}[part]
        return [fmt(100*sum(r[3][i][j] for r in sub),den) for j,den in enumerate((n,len(sub)))]
    def sev(i,part=''):
        scores=[]
        for j in range(2,8):
            sub=[r for r in matched(j) if r[0].startswith(part)]
            assert len(sub)=={'':517,'explicit':279,'implicit':238}[part]-(3 if j==7 and part!='explicit' else 0)
            scores.append(fmt(sum(r[3][i][j] for r in sub),len(sub),2))
        return scores
    rows = [acc(i)+sev(i) for i in range(5)]
    main = [acc(i,'explicit')+acc(i,'implicit')+rows[i][:3] for i in range(5)]
    assert Counter(r[2] for r in g)=={'GRADED':535,'INVALID_FULL_RANK':58,'PENDING_DELIVERY_UNKNOWN':7}
    pending=[r for r in g if r[2]=='PENDING_DELIVERY_UNKNOWN']
    for j,d,slack,want in [(0,1906,sum(r[1] for r in pending),['66.79','68.47']),(1,600,len(pending),['59.83','61.00'])]:
        good=sum(r[3][4][j] or 0 for r in g)
        assert [fmt(100*(good+b),d,2) for b in [0,slack]]==want
    for j,den,want in [(0,1906,'74.76'),(1,600,'58.67')]:
        assert fmt(100*sum(r[3][1][j] for r in g),den,2)==want
    groups=[acc(i,'explicit')[1:]+sev(i,'explicit')[:1]+
            acc(i,'implicit')[1:]+sev(i,'implicit')[:1] for i in range(5)]
    sub=[sev(i,k) for k in ('explicit','implicit') for i in (1,4)]
    return main,groups,rows,sub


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


def components():
    rows=load('ablation_pairs.json')
    assert len(rows)==600
    assert Counter(r[2] for r in rows)=={0:250,1:295,2:55}
    for _,n,changed,*arms in rows:
        assert len(arms)==3
        for i,arm in enumerate(arms):
            assert len(arm)==len(METRICS)
            assert 0<=arm[0]<=n and arm[1]==int(arm[0]==n)
            assert all(0<=s<=5 for s in arm[2:])
            if i!=changed:
                assert arm==arms[0]
    a=[2*v[1]-u[1]-w[1] for _,_,_,v,u,w in rows]
    assert (a.count(1),a.count(-1))==(99,67)
    assert sum(r[3][1] for r in rows)==400 and 400-sum(a)==368
    # Split whole-answer flips by errors on the losing side, not profile size.
    flips=Counter()
    for (_,n,action,full,veto,proj),d in zip(rows,a):
        if not d:
            continue
        failed=full if d<0 else (veto if action==1 else proj)
        flips[action,min(2,n-failed[0]),d]+=1
    assert [[flips[action,b,d] for b in (1,2) for d in (1,-1)] for action in (1,2)]==[
        [50,60,37,3],[9,3,3,1]]
    def mcnemar(win,loss):
        n=win+loss
        return round(2*sum(comb(n,i) for i in range(min(win,loss)+1))/(2**n),3)
    wl=[[sum(flips[action,b,d] for b in (1,2)) for d in (1,-1)] for action in (1,2)]
    assert wl==[[87,63],[12,4]]
    assert [mcnemar(*v) for v in [*wl,list(map(sum,zip(*wl)))]]==[.060,.077,.016]
    def by_type(part):
        return [r for r in rows if part in r[0]]
    def gain(part,i):
        return sum(r[3][1]-r[3+i][1] for r in by_type(part))
    assert [gain(part,1) for part in ('explicit','implicit','multi','single')]==[11,13,39,-15]
    assert [gain(part,2) for part in ('explicit','implicit')]==[3,5]
    assert Counter((r[2],r[1]>1) for r in rows if r[2])=={(1,False):163,(1,True):132,(2,True):55}
    single=Counter(r[3][1]-r[4][1] for r in by_type('single') if r[2]==1)
    assert (single[1],single[-1])==(32,47)
    assert (flips[1,1,1]-single[1],flips[1,1,-1]-single[-1])==(18,13)
    def panel(sub,arms):
        n=len(sub)
        positions=sum(r[1] for r in sub)
        result=[]
        for i in arms:
            m,a,*s=map(sum,zip(*(r[3+i] for r in sub)))
            result.append([fmt(100*m,positions,2),fmt(100*a,n,2),*[fmt(z,n,2) for z in s]])
        return result
    detail=[]
    for k,n,pref in [('',600,1906),('explicit',300,953),('implicit',300,953)]:
        sub=by_type(k)
        assert (len(sub),sum(r[1] for r in sub))==(n,pref)
        detail+=panel(sub,range(3))
    for i in (1,2):
        detail+=panel([r for r in rows if r[2]==i],(0,i))
    summary=[detail[i][:3]+[detail[i+3][1],detail[i+6][1]] for i in range(3)]
    return summary,detail


def pairs():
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
    for j in (0,1):
        assert all(pair(r,'writer','orig')[j]>=pair(r,'withheld','orig')[j] for r in cases)
    assert sum(all(pair(r,a,'alt')==(1,1) for a in ['writer','withheld']) for r in wins)==8
    assert sum(pair(r,'writer','alt')==(0,0) and pair(r,'withheld','alt')==(1,1) for r in wins)==2
    assert sum(r['changed'] for r in cases)==28
    def drive(r):
        return ('C' in r['roles'])+int(any(r['roles'][i]=='C' for i in r['visible']))
    assert Counter(map(drive,cases))=={2:23,1:7,0:17}
    assert all(drive(r)==2 for r in wins)
    for group,expected in enumerate([[[16,14],[16,14]],[[2,1],[2,1]],[[21,19],[5,4]]]):
        assert [list(map(sum,zip(*(pair(r,a,'orig') for r in cases if drive(r)==group))))
                for a in ['writer','withheld']]==expected
    for j,expected in enumerate([(34.0,21.3,48.9),(31.9,19.1,44.7)]):
        diff=[pair(r,'writer','orig')[j]-pair(r,'withheld','orig')[j] for r in cases]
        rng=Random(4701)
        n=len(diff)
        boot=sorted(100*sum(rng.choices(diff,k=n))/n for _ in range(10000))
        assert tuple(round(x,1) for x in (100*sum(diff)/n,boot[249],boot[9749]))==expected
    base={r['row']:r for r in cases}
    rows=load('withdrawal_grades.json')
    assert len({v['row'] for v in rows})==len(rows)==10
    assert all(base[v['row']]['changed'] and len(set(v['removed']))==len(v['removed']) for v in rows)
    assert Counter(base[v['row']]['roles'][i] for v in rows for i in v['removed'])=={'A':18,'B':6,'C':1}
    assert list(map(sum,zip(*(v['references'] for v in rows))))==[8,18,6]
    for j,key in enumerate(('glm-5.3-flash','deepseek-flash')):
        grades=[(int(v['unrestricted'][key]),int(v['records'][key]),
                 pair(base[v['row']],'writer','orig')[j]) for v in rows]
        assert list(map(sum,zip(*grades)))==[[8,8,8],[8,7,7]][j]
        assert [sum(c-b==d for _,b,c in grades) for d in (1,-1)]==[[0,0],[1,1]][j]


def delta(rows):
    result=[]
    for j,col in enumerate(zip(*rows)):
        *base,last=map(D,col)
        strongest=(min if j==6 else max)(base)
        result.append(f'{last-strongest:+f}')
    return result


def refreshed():
    main,groups,q,sub=qwen()
    gmain,ggroups,g,gsub=gpt()
    ablation,detail=components()
    pairs()
    return {1:main+[delta(main)]+gmain+[delta(gmain)],3:persist(),4:groups+ggroups,
            5:ablation,7:[v[2:] for v in q+g],8:sub+gsub,9:q+[None]*5+g+[None]*5,
            10:detail}


if __name__=='__main__':
    for i,v in refreshed().items():
        print(i,v)
