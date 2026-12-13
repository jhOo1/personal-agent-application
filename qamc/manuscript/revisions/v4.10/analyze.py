"""Question-level paired estimates and stage checks for the role substitutions."""
from collections import Counter
from pathlib import Path
import json
from math import comb
from random import Random

HERE = Path(__file__).resolve().parent
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
ARMS = ('plain_empty','plain_full','empty','raw','off','compiled','deployed')
TITLES = ('Plain empty','Plain full','Planned empty','Planned full','Both off, fixed writer',
          'Compiled, fixed writer','QAMC as deployed')


def load(folder=HERE):
    def read(name):
        return json.loads((folder/name).read_bytes())
    data = read('full.json')
    labels = read('full_labels.json')
    meta = json.loads((HERE/'manifest.json').read_bytes())
    assert len(data) == 60 and len(labels) == 40 and len(set(meta['ids'])) == 20
    expected = [(i,c,p) for i,p in zip(meta['ids'],meta['positions']) for c in 'ABC']
    assert [(r['id'],r['role'],r['target']) for r in data] == expected
    assert Counter(meta['positions']) == {x:5 for x in range(4)}
    assert {(r['id'], r['judge']) for r in labels} == {(i,j) for i in meta['ids'] for j in JUDGES}
    for k in range(0,len(data),3):
        group=data[k:k+3]
        for arm in ('empty','plain_empty'):
            assert len({r['arms'][arm]['sha'] for r in group}) == 1
        for r in group:
            assert set(r['arms']) == set(ARMS)
            assert r['arms']['empty']['visible'] == []
            assert r['arms']['raw']['visible'] == ['M0','M1','M2','M3']
            for arm in ARMS:
                a = r['arms'][arm]
                for j in JUDGES:
                    assert a[j]['suitable'] in ('0','1',None)
                    assert a[j]['use'] is None or (len(a[j]['use']) == 4 and set(a[j]['use']) <= set('01'))
            for a in ('empty','raw','off','compiled'):
                for b in ('empty','raw','off','compiled'):
                    if r['arms'][a]['packet'] == r['arms'][b]['packet']:
                        assert r['arms'][a]['sha'] == r['arms'][b]['sha']
    return data, labels


def counts(r, arm, j):
    outcome = r['arms'][arm][j]
    use = outcome['use']
    values = Counter(n=1, graded=int(use is not None), delivered=int(bool(r['arms'][arm]['sha'])),
                     suitable=int(outcome['suitable']=='1'), quality_n=int(outcome['suitable'] is not None))
    if use is None:
        return values
    gold = ['A']*4
    gold[r['target']] = r['role']
    target = ''.join('0' if c=='A' else '1' for c in gold)
    for t,c in zip(gold,use):
        values[t+'_n'] += 1
        values[t] += int((t == 'A') == (c == '0'))
    values['whole'] = int(target==use)
    values['common'] = sum(int(c=='0') for i,c in enumerate(use) if i != r['target'])
    values['slot'] = int(use[r['target']]=='1')
    return values


def metrics(data, arm, j, role=None):
    rows=[r for r in data if role is None or r['role']==role]
    val=Counter()
    for r in rows:
        val.update(counts(r,arm,j))
    assert val['A_n']+val['B_n']+val['C_n']==4*val['graded']
    return val


def contrast(data, j, a='compiled', b='raw', field='whole'):
    diffs=[counts(r,a,j)[field]-counts(r,b,j)[field] for r in data]
    changes=[sum(diffs[i:i+3]) for i in range(0,len(diffs),3)]
    rng=Random(4917)
    boot=sorted(100*sum(rng.choices(changes,k=len(changes)))/len(diffs) for _ in range(10000))
    wins=sum(x>0 for x in changes)
    losses=sum(x<0 for x in changes)
    n=wins+losses
    p=min(1, 2*sum(comb(n,i) for i in range(min(wins,losses)+1))/2**n)
    return dict(delta=100*sum(changes)/len(diffs), lo=boot[249],hi=boot[9749],win=wins,loss=losses,p=p)


def routes(data):
    return {role: Counter(r['route'] for r in data if r['role']==role) for role in 'ABC'}


def readers(data, arm):
    groups=[data[i:i+3] for i in range(0,len(data),3)]
    def seen(r):
        return r['arms'][arm]['visible']
    def retained(r):
        v=seen(r)
        return v is not None and f"M{r['target']}" in v
    return dict(
        open=[sum(bool(seen(g[i])) for g in groups) for i in range(3)],
        target=[sum(retained(g[i]) for g in groups) for i in range(3)],
        switch=sum(seen(g[0])==[] and bool(seen(g[2])) for g in groups),
        isolated=sum(seen(g[0])==[] and retained(g[2]) for g in groups),
        missing=sum(seen(r) is None for r in data))


def tags(labels,j):
    x=Counter((y,z) for r in labels if r['judge']==j and r['guess'] for y,z in zip(r['gold'],r['guess']))
    return [sum(n for (a,b),n in x.items() if a==b),sum(x.values()),
            sum(n for (a,b),n in x.items() if (a=='A')==(b=='A'))]


def frac(c, key):
    return f"{c[key]}/{c[key+'_n']}"


def table(data,j):
    for arm, label in zip(ARMS,TITLES):
        m=metrics(data,arm,j)
        yield [label, m['graded'], frac(m,'A'),frac(m,'B'),frac(m,'C'),
               *[metrics(data,arm,j,r)['whole'] for r in 'ABC'],m['whole'],
               f"{m['suitable']}/{m['quality_n']}"]


def report(data,labels):
    print("Routes",routes(data))
    print('Task plans',sum(r['plan'] for r in data[::3]))
    for k in ('off','compiled'):
        print('Exposure', k, readers(data,k))
    print("Identical planned and deployed",sum(
        r['arms']['compiled']['sha']==r['arms']['deployed']['sha'] and bool(r['arms']['deployed']['sha']) for r in data))
    print('Deliveries', {a:sum(bool(r['arms'][a]['sha']) for r in data) for a in ARMS})
    for j in JUDGES:
        print(j, 'source check (exact / valid / binary)',tags(labels,j))
        for line in table(data,j):
            print(*line)
        print('Paired difference',contrast(data,j))


if __name__ == '__main__':
    import sys
    report(*load(Path(sys.argv[1]) if len(sys.argv)>1 else HERE))
