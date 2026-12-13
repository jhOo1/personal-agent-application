"""Reallocate a fixed number of full-profile openings within each question.

This is an exact finite reference distribution, conditional on the two observed
answers (empty/full) per profile. It does not sample the writer or the grader.
"""
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
from math import comb,prod
from fractions import Fraction
import json

ROOT=Path(__file__).resolve().parent
JUDGES=('glm-5.3-flash','deepseek-flash')


def load(folder):
    rows=json.loads((folder/'prior_full.json').read_bytes())
    assert len(rows)==80 and len({(r['id'],r['role']) for r in rows})==80
    for item in json.loads((folder/'recovered.json').read_bytes()):
        r,=[r for r in rows if (r['id'],r['role'])==(item['id'],item['role'])]
        assert r['arms'][item['key']]['sha']==item['sha']
        for a in r['arms'].values():
            if a['sha']==item['sha']:
                g=a[item['judge']]
                assert g[item['endpoint']] in (None,item['value'])
                g[item['endpoint']]=item['value']
    pool=defaultdict(list)
    for r in rows:
        if r['id']==147: continue  # Same screened roster as Figure 3.
        a=r['arms']
        assert a['gate']==a['raw' if a['compiled']['visible'] else 'empty']
        assert len(a['raw']['visible'])==4 and not a['empty']['visible']
        for k in ('raw','empty'):
            for j in JUDGES:
                assert a[k][j]['suitable'] in ('0','1')
                assert len(a[k][j]['use'])==4 and set(a[k][j]['use'])<=set('01')
        pool[r['id']].append(r)
    assert len(pool)==19 and all(''.join(r['role'] for r in v)=='ABCD' for v in pool.values())
    return pool


def score(r,k,j,metric):
    y=r['arms'][k][j]
    if metric=='suitable':return int(y['suitable'])
    assert metric=='exact'
    return int(y['use']==''.join('0' if a=='A' else '1' for a in r['labels']))


def analyze(pool,judge,metric,roles='ABC',selector='compiled'):
    pmf=Counter({0:1})
    ref=Fraction()
    actual=op=lo=hi=0
    ncomb=[]
    for group in pool.values():
        rs=[r for r in group if r['role'] in roles]
        kept=[bool(r['arms'][selector]['visible']) for r in rs]
        m=sum(kept)
        op+=m
        zero=sum(score(r,'empty',judge,metric) for r in rs)
        delta=[score(r,'raw',judge,metric)-score(r,'empty',judge,metric) for r in rs]
        actual+=zero+sum(v for v,y in zip(delta,kept) if y)
        lo+=zero
        hi+=zero+sum(delta)
        ref+=zero+Fraction(m*sum(delta),len(rs))
        d=Counter(zero+sum(z) for z in combinations(delta,m))
        ncomb.append(comb(len(rs),m))
        assert sum(d.values())==ncomb[-1]
        new=Counter()
        for x,a in pmf.items():
            for y,b in d.items():
                new[x+y]+=a*b
        pmf=new
    total=sum(pmf.values())
    assert total==prod(ncomb) and sum(x*n for x,n in pmf.items())==total*ref
    tail=sum(n for x,n in pmf.items() if x>=actual)
    return dict(open=op,empty=lo,full=hi,observed=actual,mean=round(float(ref),4),
                delta=round(float(actual-ref),4),at_least_observed=tail,total=total,
                fraction=round(tail/total,9))


def report(folder=ROOT):
    pool=load(folder)
    return {roles:{policy:{metric:[analyze(pool,j,metric,roles,policy) for j in JUDGES]
                    for metric in ['suitable','exact']} for policy in ['compiled','prior']}
            for roles in ('ABC','ABCD')}


if __name__=='__main__':
    source = ROOT if (ROOT/'prior_full.json').exists() else ROOT.parent/'profile_switch_v1'
    print(json.dumps(report(source),indent=1))
