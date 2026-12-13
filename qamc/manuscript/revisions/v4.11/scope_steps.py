"""Recombine observed fixed-writer inputs by the compiler's original access decision."""
from copy import deepcopy
from pathlib import Path

if __package__:
    from .analyze import JUDGES, load, metrics, counts, contrast
else:
    from analyze import JUDGES, load, metrics, counts, contrast


def steps(data):
    rows=deepcopy(data)
    for row in rows:
        arms=row['arms']
        exposed=arms['compiled']['visible']
        assert exposed is not None
        if not exposed:
            assert arms['compiled']['packet']==arms['empty']['packet']
        # No outcome, preference label, source index, or evaluator enters this choice.
        arms['gate']=arms['raw'] if exposed else arms['empty']
    return rows


def change_sets(rows,j,a,b):
    delta={(r['id'],r['role']): counts(r,a,j)['whole']-counts(r,b,j)['whole']
           for r in rows}
    return ({k for k in delta if delta[k]>0},{k for k in delta if delta[k]<0})


def study(data):
    rows=steps(data)
    assert len(rows)==60 and len({(r['id'],r['role']) for r in rows})==60
    assert sum(bool(r['arms']['compiled']['visible']) for r in rows)==19
    corrections=[]
    for j in JUDGES:
        open_wins,open_losses=change_sets(rows,j,'gate','raw')
        w,l=change_sets(rows,j,'compiled','gate')
        assert all(role!='C' for i,role in open_wins|open_losses)
        assert not l and len(w)==5
        for r in rows:
            if (r['id'],r['role']) not in w:
                continue
            assert r['role']=='C' and r['route']=='SPECIALIST_COMPACT'
            k=r['target']
            assert r['arms']['compiled']['visible']==[f'M{k}']
            assert r['arms']['gate'][j]['use'][k]=='1'
            assert r['arms']['gate'][j]['use'].count('1')>1
            assert r['arms']['compiled'][j]['use'].count('1')==1
        corrections.append(w)
    assert corrections[0]==corrections[1]
    return rows,sorted(i for i,_ in corrections[0])


def trace(rows,j):
    for k in ('empty','raw','gate','compiled'):
        m=metrics(rows,k,j)
        yield (k,*(metrics(rows,k,j,t)['whole'] for t in 'ABC'),
               m['whole'],m['C'],m['suitable'],m['quality_n'])


def exposed(rows,j):
    subset=[r for r in rows if r['role']=='C' and
            f"M{r['target']}" in r['arms']['compiled']['visible']]
    assert len(subset)==18
    assert sum(len(r['arms']['compiled']['visible'])-1 for r in subset)==26
    for k in ('empty','raw','off','compiled','deployed'):
        m=metrics(subset,k,j)
        yield (k,m['C'],m['whole'],m['common'],m['suitable'],m['quality_n'])


if __name__=='__main__':
    data,_=load(Path(__file__).resolve().parent)
    rows,ids=study(data)
    print('Same five corrections under both graders',ids)
    for j in JUDGES:
        print(j)
        print('Arm, exact A/B/C, exact total, Drive expressed, suitable, graded')
        for row in trace(rows,j):
            print(*row)
        for a,b in [('gate','raw'),('compiled','gate')]:
            print(a,b,contrast(rows,j,a,b))
        print('Arm, Drive, exact, Ignore omitted, suitable, graded on exposed Drive')
        for row in exposed(rows,j):
            print(*row)
