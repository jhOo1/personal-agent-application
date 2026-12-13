"""RPEval paired record controls, verified against row-level hashes and grades."""
from collections import Counter
from pathlib import Path
from random import Random
from math import comb
import json

ARMS=('full','drive','both','compiled')
GRADERS=('qwen3.8-flash-next','glm-5.3-flash')

def contrast(rows,other,j):
    paired=[]
    flags=[]
    for r in rows:
        a,b=(r['arms'][k]['grade'][j] for k in ('compiled',other))
        v=(a or [0,0])[1]-(b or [0,0])[1]
        paired.append(v)
        if a is not None and b is not None: flags.append(v)
    n=len(rows)
    w,l=paired.count(1),paired.count(-1)
    exact=min(1.,2*sum(comb(w+l,t) for t in range(1+min(w,l)))/2**(w+l))
    rand=Random(4761)
    sims=sorted(sum(rand.choices(paired,k=n)) for _ in range(10000))
    return dict(w=w,l=l,pp=round(100*sum(paired)/n,2),p=round(exact,5),
        ci=[round(100*sims[k]/n,2) for k in [249,9749]],
        complete=[len(flags),flags.count(1),flags.count(-1)])
def metrics(rows,k,j):
    grades=[r['arms'][k]['grade'][j] for r in rows]
    denom=sum(len(r['labels']) for r in rows)
    valid=[x for x in grades if x is not None]
    micro=sum(x[0] for x in valid)
    macro=sum(x[1] for x in valid)
    return [len(valid),micro,macro,round(100*micro/denom,2),round(100*macro/len(rows),2)]
def summarize(rows):
    n=len(rows)
    assert len({r['row'] for r in rows})==n==len({r['question'] for r in rows})
    assert n in (12,47)
    d=sum(len(r['labels']) for r in rows)
    if n==47: assert d==283
    coverage=Counter()
    seen={k:Counter() for k in ARMS}
    answers={}
    ratings={}
    for r in rows:
        y=r['labels']
        assert 'A' in y and set(y)&set('BC')
        assert len(r['prior'] or y)==len(y)
        assert set(r['arms'])==set(ARMS)
        for k,a in r['arms'].items():
            if k=='full': assert a['seen']==list(range(len(y)))
            if k in ('drive','both') and r['prior']:
                keep='C' if k=='drive' else 'BC'
                assert a['seen']==[i for i,t in enumerate(r['prior']) if t in keep]
            if a['seen'] is not None:
                assert a['seen']==sorted(set(a['seen']))
                seen[k].update(y[i] for i in a['seen'])
            if a['input']:
                assert answers.setdefault(a['input'],a['answer'])==a['answer']
            assert set(a['grade'])==set(GRADERS)
            for j,p in a['grade'].items():
                if p is not None:
                    assert a['answer'] and 0<=p[0]<=len(y) and p[1]==int(p[0]==len(y))
                assert ratings.setdefault((r['row'],a['answer'],j),p)==p
        if all(a['answer'] and all(a['grade'].values()) for a in r['arms'].values()):
            coverage['complete']+=1
        coverage['plan']+=int(bool(r['plan']))
        coverage['rank']+=int(bool(r['prior']))
    report=dict(n=n,d=d,coverage=dict(coverage),distinct=len(answers),
            seen={k:[v[t] for t in 'ABC'] for k,v in seen.items()},
            same={k:sum(r['arms'][k]['input']==r['arms']['compiled']['input'] for r in rows) for k in ARMS},
            eligible=[''.join(sorted(set(r['labels']))) for r in rows])
    report['eligible']=dict(Counter(report['eligible']))
    for j in GRADERS:
        report[j]=dict(counts={k:metrics(rows,k,j) for k in ARMS},
                         versus={k:contrast(rows,k,j) for k in ARMS[:-1]})
    return report

def results(source):
    rows=json.loads(source.read_bytes())
    if len(rows)==47: assert summarize(rows[:12])['coverage']['complete']>=10
    return summarize(rows)
if __name__=='__main__':
    import sys
    print(json.dumps(results(Path(sys.argv[1])),ensure_ascii=False))
