"""All 48 questions, using the prior direct comparisons as a necessary condition."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE if (HERE/'duels.py').exists() else HERE.parent/'paired_preference_v1'))
import duels


def passes(matrix, *, initial=False, favorable=False):
    assert len(matrix)==2
    ok = True
    for s,judges in enumerate(matrix):
        assert len(judges)==2
        for votes in judges:
            assert len(votes)==2
            for order,v in enumerate(votes):
                assert v in ('A','B','U','T',None)
                target = 'A' if order==(s if initial else 0) else 'B'
                if v!=target and not (favorable and v in ('U',None)):
                    ok=False
    return ok


def schedule():
    old=duels.read(duels.HERE/'duels.json')
    assert len(old)==48
    items=[]
    for b,rows in enumerate(duels.original()):
        for q,r in enumerate(rows):
            v=old[b*24+q]
            assert (v['block'],v['q'])==(b,q)
            a,c=r['slots']['compiled']
            e,=r['slots']['empty']
            assert e is not None
            status='missing' if None in (a,c) else 'identical' if a==c else 'compare'
            assert status==v['status'] and (v['votes'] is not None)==(status=='compare')
            strict=possible=False
            if status=='compare':
                strict=passes(v['votes'],initial=True)
                possible=passes(v['votes'],initial=True,favorable=True)
                status='excluded' if not possible else 'reuse' if e in (a,c) else 'compare'
            items.append(dict(block=b,q=q,status=status,strict=strict,possible=possible,
                              earlier=duels.initial(r)[0]))
    assert [sum(x['strict'] for x in items if x['block']==b) for b in (0,1)]==[13,10]
    assert [sum(x['possible'] for x in items if x['block']==b) for b in (0,1)]==[13,12]
    assert [(x['block'],x['q']) for x in items if x['status']=='reuse']==[(0,11)]
    assert sum(x['status']=='compare' for x in items)==24
    return items


def report(rows):
    expected=schedule()
    out=[]
    assert len(rows)==len(expected)
    for b in (0,1):
        pairs=[]; collected=[]; certified=[]; admissible=[]; old=[]; counts=[]; groups=[]
        for i in range(b*24,b*24+24):
            item=expected[i]
            row=rows[i]
            assert item['q']==i%24 and row==dict(**item,votes=row['votes'])
            q=item['q']
            if item['earlier']=='beats_shared': old.append(q)
            if item['strict']: pairs.append(q)
            if item['status']=='compare':
                v=row['votes']
                win=passes(v)
                canwin=passes(v,favorable=True)
                counts.extend(duels.stable(t,0) for s in v for t in s)
                collected.extend(x for s in v for t in s for x in t)
            else:
                assert row['votes'] is None
                win=canwin=item['status']=='reuse'
            if item['strict'] and win:
                certified.append(q)
                groups.append(item['earlier'])
            if item['possible'] and canwin: admissible.append(q)
        assert len(collected)==96 and set(certified)<=set(admissible)
        assert len(old)==[5,3][b]
        out.append(dict(n=24,first=len(pairs),ordinal=len(certified),upper=len(admissible),
                        additive=len(old),both=len(set(certified)&set(old)),
                        judgments=len(collected),parsed=sum(x is not None for x in collected),
                        by_original_test={k:groups.count(k) for k in sorted(set(groups))},
                        cells=duels.count(counts,duels.ITEMS)))
    return out


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Use assertions')
    print(json.dumps(report(duels.read(HERE/'third.json')),indent=2))
