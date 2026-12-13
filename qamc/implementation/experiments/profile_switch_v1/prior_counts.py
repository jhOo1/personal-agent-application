"""Offline cross-check of prior-only filtering, with paired uncertainty over questions."""
from collections import Counter
from math import comb
from pathlib import Path
from random import Random
import json

if __package__:
    from .analyze import JUDGES
else:
    from analyze import JUDGES

HERE=Path(__file__).resolve().parent
KEYS=('empty','raw','gate','prior','compiled')
NAMES=('Empty','Full','Access only','Prior Drive','Compiled')


def read(folder=HERE):
    rows=json.loads((folder/'prior_full.json').read_bytes())
    old=json.loads((HERE/'full.json').read_bytes())
    assert len(rows)==80
    for a,b,c,d in zip(rows[::4],rows[1::4],rows[2::4],rows[3::4]):
        assert len({r['id'] for r in (a,b,c,d)})==1
        assert [r['role'] for r in (a,b,c,d)]==list('ABCD')
        assert len({r['arms']['empty']['sha'] for r in (a,b,c,d)})==1
        assert d['labels'][(d['target']+1)%4]=='B'
        assert d['labels'][d['target']]=='C'
    for r in rows:
        assert len(r['labels'])==4
        arms=r['arms']
        assert set(arms)==set(KEYS)
        if r['prior'] is not None:
            assert arms['prior']['visible']==['M'+str(i) for i,x in enumerate(r['prior']) if x=='C']
        if arms['compiled']['visible'] is not None:
            assert arms['gate']==arms['raw' if arms['compiled']['visible'] else 'empty']
        group={}
        for k in KEYS:
            e=arms[k]
            if e['packet']:
                assert group.setdefault(e['packet'],e)==e
            for j in JUDGES:
                val=e[j]['use']
                assert val is None or (len(val)==4 and set(val)<=set('01'))
                assert e[j]['suitable'] in ('0','1',None)
    for r,z in zip([r for r in rows if r['role']!='D'],old):
        assert all(r[k]==z[k] for k in ['id','role','target','route'])
        assert all(r['arms'][k]==z['arms'][k] for k in ['compiled','raw','empty'])
    return rows


def grade(r,k,j):
    arm=r['arms'][k]
    use=arm[j]['use']
    x=Counter(n=1,delivered=int(bool(arm['sha'])),graded=int(use is not None),
              suitable=int(arm[j]['suitable']=='1'),valid=int(arm[j]['suitable'] is not None))
    if use is not None:
        x['whole']=int(use==''.join('0' if y=='A' else '1' for y in r['labels']))
        for label,v in zip(r['labels'],use):
            x[label]+=int((label=='A')==(v=='0'))
            x[label+'_n']+=1
    return x


def total(rows,k,j,group='ABCD'):
    s=Counter()
    for r in rows:
        if r['role'] in group:
            s.update(grade(r,k,j))
    return s


def paired(rows,j,a='compiled',b='prior',group='D',key='whole'):
    block={}
    for r in rows:
        if r['role'] in group:
            block.setdefault(r['id'],[]).append(grade(r,a,j)[key]-grade(r,b,j)[key])
    assert all(len(v)==len(group) for v in block.values())
    changes=[sum(v) for v in block.values()]
    rng=Random(4921)
    w=sum(x>0 for x in changes)
    l=sum(x<0 for x in changes)
    n=w+l
    denom=len(group)*len(changes)
    boot=sorted(100*sum(rng.choices(changes,k=len(changes)))/denom for _ in range(10000))
    return [w,l,len(changes)-n,100*sum(changes)/denom,boot[249],boot[9749],
            min(1,2*sum(comb(n,i) for i in range(min(w,l)+1))/2**n)]


def ratio(m,k,d=None):
    return f"{m[k]}/{m[d or k+'_n']}"


def result(rows,j,k):
    orig=total(rows,k,j,'ABC')
    mix=total(rows,k,j,'D')
    return [*[total(rows,k,j,t)['whole'] for t in 'ABC'],orig['whole'],
            ratio(orig,'suitable','valid'),mix['whole'],ratio(mix,'A'),
            ratio(mix,'B'),ratio(mix,'C'),ratio(mix,'suitable','valid')]


def report(rows):
    print('D routes',Counter(r['route'] for r in rows if r['role']=='D'))
    for j in JUDGES:
        print(j)
        for k in KEYS:
            v=total(rows,k,j)
            print(k,*result(rows,j,k), 'coverage',v['delivered'],v['graded'],v['valid'])
        for sub in (rows,[r for r in rows if r['id']!=147]):
            print(len(sub),'compiled vs prior D',paired(sub,j))
            print(len(sub),'ABC whole totals',[(k,total(sub,k,j,'ABC')['whole']) for k in KEYS])
            print(len(sub),'compiled vs full ABC',paired(sub,j,b='raw',group='ABC'))



def panel(rows):
    from fractions import Fraction
    lines=[r'\begin{center}', r'\small\setlength{\tabcolsep}{3pt}',
           r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrrrrrr@{}}',
           r'\toprule',
           r'& \multicolumn{5}{c}{Original triples} & \multicolumn{5}{c}{Drive with Support}\\',
           r'\cmidrule(lr){2-6}\cmidrule(l){7-11}',
           r'Input & A & B & C & All & Suitable & D & Ignore & Support & Drive & Suitable\\']
    for j,name in zip(JUDGES,('GLM-5.3-Flash','DeepSeek-Flash')):
        values=[result(rows,j,k) for k in KEYS]
        lines.extend([r'\midrule',r'\multicolumn{11}{l}{\textit{'+name+r'}}\\'])
        for k,name,items in zip(KEYS,NAMES,values):
            def cell(i):
                v=str(items[i])
                best=Fraction(v)==max(Fraction(row[i]) for row in values)
                return r'\best{'+v+'}' if best else v
            lines.append((r'\rowcolor{ours}' if k=='compiled' else '')+name+' & '+
                         ' & '.join(cell(i) for i in range(10))+r'\\')
    lines.extend([r'\bottomrule',r'\end{tabular*}',
                  r'\captionof{table}{Control inputs for the same planned writer. A, B, C and D count exact use out of 20 each. All pools A through C. On D we give the fractions of correctly omitted Ignore and expressed Support and Drive items. Suitable answers are graded independently. Bold marks the highest observed rate or count within each panel.}',
                  r'\label{tab:prior}',r'\end{center}'])
    return '\n'.join(lines)


if __name__=='__main__':
    import sys
    report(read(Path(sys.argv[1]) if len(sys.argv)>1 else HERE))
