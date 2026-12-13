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

def align(rows,k,empty=False):
    # Per response: regardless of the error locations, no more than
    # n - hits of the omitted supports can have been counted as errors.
    out=Counter()
    for r in rows:
        a=r['arms'][k]
        assert a['seen'] is not None
        if empty and a['seen']: continue
        n=sum(y=='B' and t not in a['seen'] for t,y in enumerate(r['labels']))
        if not n: continue
        out['questions']+=1
        out['positions']+=n
        errors=[]
        for g in GRADERS:
            grade=a['grade'][g]
            assert grade is not None
            errors.append(len(r['labels'])-grade[0])
            out[g]+=max(0,n-errors[-1])
        out['shared']+=max(0,n-sum(errors))
        if sum(errors)==0:
            out['both_whole']+=1
            out['whole_positions']+=n
    return dict(out)

def choices(path,orig):
    import menus
    items=menus.verify()
    rows=json.loads(path.read_bytes())
    base=json.loads(orig.read_bytes())['rows']
    assert len(rows)==len(base)==len(items)==16
    n=0
    hits=[]
    for (task,gold),r,b in zip(items,rows,base):
        assert r['public']==b['public']==menus.digest(task)
        assert len(r['prior'])==3 and set(r['prior'])<=set('ABC')
        assert r['visible']==['M'+str(i) for i,k in enumerate(r['prior']) if k in 'BC']
        assert b['arms']['prior']['visible']==['M'+str(i) for i,k in enumerate(r['prior']) if k=='C']
        assert sorted(gold['roles'][int(i[1:])] for i in r['visible'])==['required','secondary']
        matches=[k for k,a in b['arms'].items() if a['request']==r['request']]
        assert matches==r['shared']
        for k in matches:
            assert b['arms'][k]['choice']==r['choice'] and b['arms'][k]['answer']==r['answer']
        n+=not matches
        hits.append(int(r['choice']==gold['winner']))
    assert n==11 and all(a['request']!=b['request'] for a,b in zip(rows[::2],rows[1::2]))
    pairs=sum(a*b for a,b in zip(hits[::2],hits[1::2]))
    return sum(hits),pairs

def mixed_table(d):
    names=['Full','Prior Drive','Prior Drive + Support',r'\rowcolor{ours}Compiled']
    data=[]
    for k in ARMS:
        a,b=[d[j]['counts'][k] for j in GRADERS]
        data.append([*d['seen'][k], *a[:3], *b[:3]])
    rows=[]
    for name,row in zip(names,data):
        cells=[str(x) for x in row]
        for q in (4,5,7,8):
            if row[q]==max(v[q] for v in data):
                cells[q]=r'\best{'+cells[q]+'}'
        rows.append(' & '.join([name]+cells)+r'\\')
    return '\n'.join(rows)

def check_extra(folder):
    import bounds
    b=bounds.results(folder/'strata.json')
    assert b['equal_question']['systems']==[22.25,481/12]
    assert b['equal_question']['joint']==[5.5,325/12]
    assert b['all']['systems']==[95.,97.] and b['all']['joint']==[47.,47.]
    assert b['skip_shared']==dict(weight=265,systems=[62,101])
    assert b['mixed_skip_shared']==dict(weight=171,systems=[3,79])
    cells=choices(folder/'tie_both.json',folder/'tie_full.json')
    assert cells==(16,8)
    path=folder/'mixed47.json'
    d=results(path)
    rows=json.loads(path.read_bytes())
    assert d['coverage']==dict(complete=46,plan=46,rank=47) and d['distinct']==159
    assert d['eligible']=={'AB':17,'AC':16,'ABC':14}
    assert d['same']['drive']==17 and d['d']==283
    assert [d[j]['versus']['drive']['complete'] for j in GRADERS]==[[47,0,7],[47,0,12]]
    assert [d[j]['versus']['both']['complete'] for j in GRADERS]==[[47,10,6],[46,8,4]]
    assert [d[j]['versus']['drive']['ci'] for j in GRADERS]==[[-25.53,-6.38],[-38.3,-12.77]]
    assert [d[j]['versus']['drive']['p'] for j in GRADERS]==[0.01562,0.00049]
    for key,values in [('drive',(37,30,34,29,16,23,19)),('compiled',(35,25,26,22,18,25,19))]:
        a=align(rows,key)
        e=align(rows,key,True)
        assert (a['positions'],a[GRADERS[0]],a[GRADERS[1]],a['shared'],e['questions'],e['positions'],e['shared'])==values
    assert mixed_table(d) in (folder/'weights.tex').read_text(encoding='utf8')
    import re
    lines=(folder/'channels.tex').read_text(encoding='utf8')
    values=[list(map(int,x)) for x in re.findall(r'\\pairscore\{(\d+)\}\{(\d+)\}',lines)]
    counts=[int(x) for x in re.findall(r'\\issue\{(\d+)\}',lines)]
    import screen19
    panel, _ = screen19.paired(folder)
    assert values == [list(panel[k,j][:2]) for k in screen19.ARMS for j in screen19.JUDGES]
    assert counts==[10,11,8,8,1,1,1,1,0,1]
    print('All bounds, record exposures, matched input controls, role grades and additional choices verified.')

if __name__=='__main__':
    import sys
    print(json.dumps(results(Path(sys.argv[1])),ensure_ascii=False))
