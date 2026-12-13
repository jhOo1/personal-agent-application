"""Recompute the action and input comparisons from the compact anonymous ledger."""
from collections import Counter
import json
import math
import random
from pathlib import Path

ARMS = ('empty','full','prior','broad','records','compiled')


def percent(v,n):
    return None if n == 0 else round(100*v/n,4)


def interval(diff):
    rng = random.Random(201714)
    n = len(diff)
    # Empirical paired resampling (including ties), nearest order statistics.
    samples = sorted(sum(rng.choices(diff,k=n)) for _ in range(10000))
    return [percent(samples[j],n) for j in (249,9749)]


def comparison(rows, base):
    w,l,unknown_up,unknown_down = 0,0,0,0
    diff=[]
    for row in rows:
        a,b = row['arms']['compiled'],row['arms'][base]
        d = a['hit'] - b['hit']
        diff.append(d)
        w += (d==1)
        l += (d==-1)
        # If both methods reuse an identical final request they share the same outcome.
        if a['request'] is not None and a['request']==b['request']:
            assert d==0
        else:
            unknown_up += (not row['gold_ok'] or not a['parsed'])
            unknown_down += (not row['gold_ok'] or not b['parsed'])
    k=w+l
    p=min(1.,sum(math.comb(k,j) for j in range(min(w,l)+1))*2/2**k)
    n=len(rows)
    assert sum(diff)==w-l
    return dict(wins=w,losses=l,ties=n-k,pp=percent(w-l,n),ci=interval(diff),
                unresolved_pp=[percent(w-l-unknown_down,n),percent(w-l+unknown_up,n)],
                p_exact=p if base=='prior' else None)


def arm_stats(rows,a):
    c=Counter()
    for row in rows:
        r = row['arms'][a]
        if r['request'] is not None:
            seen=set(r['visible'])
            required=set(row['required'])
            assert seen <= set(range(row['n'])) and required <= set(range(row['n']))
            assert len(seen)==len(r['visible']) and len(required)==len(row['required'])
            c.update(deliverable=1, correct_set=int(seen==required),seen=len(seen),
                     relevant=len(required),irrelevant=row['n']-len(required),
                     retained=len(required & seen),exposed=len(seen-required))
        else:
            assert r['visible'] is None and not r['parsed']
        assert not r['hit'] or row['gold_ok'] and r['parsed']
        c.update(parsed=int(r['parsed']),hit=r['hit'], original_syntax=int(r['strict']),
                 unresolved=int(not r['parsed'] or not row['gold_ok']))
        if row['gold_ok'] and r['parsed']:
            c.update(matched_inputs=1, missing=r['omitted'], excess=r['added'])
        for scorer in ('nlsi','taps'):
            if r[scorer+'_error'] is not None:
                c[scorer+'_errors']+=1
            else:
                c[scorer+'_n']+=1
                c[scorer+'_hit']+=r[scorer+'_exact']
                c[scorer+'_f']+=r[scorer+'_f1']
    measured=dict(n=len(rows),usable_selection=c['deliverable'],exact_selection=c['correct_set'],
                  selected=c['seen'],applicable=c['relevant'],applicable_kept=c['retained'],
                  recall=percent(c['retained'],c['relevant']),unrelated=c['irrelevant'],
                  unrelated_kept=c['exposed'],exposure=percent(c['exposed'],c['irrelevant']),
                  parsed=c['parsed'],strict=c['original_syntax'],exact=c['hit'],
                  accuracy=percent(c['hit'],len(rows)),possible=c['hit']+c['unresolved'],
                  comparable=c['matched_inputs'],omitted=c['missing'],extra=c['excess'])
    for s in ('nlsi','taps'):
        measured[s] = dict(valid=c[s+'_n'],errors=c[s+'_errors'],
                           exact=c[s+'_hit'],f1=percent(c[s+'_f'],c[s+'_n']))
    return measured


def estimate(rows):
    assert len(set(row['id'] for row in rows)) == len(rows)
    for r in rows:
        assert set(r['arms']) == set(ARMS)
        assert r['arms']['records']['visible']==r['arms']['compiled']['visible']
        assert r['arms']['empty']['visible']==[] and r['arms']['full']['visible']==list(range(r['n']))
        p,b=r['arms']['prior']['visible'],r['arms']['broad']['visible']
        assert (p is None)==(b is None) and (p is None or set(p)<=set(b))
        seen={}
        for arm in r['arms'].values():
            i=arm['request']
            if i is not None:
                assert seen.setdefault(i,arm)==arm
    return dict(n=len(rows), unavailable_gold=sum(not r['gold_ok'] for r in rows),
                initial_gold_parsed=sum(r['gold_strict'] for r in rows),
                specialist=sum(r['specialist'] for r in rows), plans=sum(r['plan'] for r in rows),
                routes=dict(Counter(r['action'] for r in rows)),
                different={a:sum(r['arms']['compiled']['request']!=r['arms'][a]['request']
                                    and r['arms']['compiled']['request'] is not None
                                    and r['arms'][a]['request'] is not None for r in rows)
                           for a in ARMS[:-1]},
                methods={a:arm_stats(rows,a) for a in ARMS},
                contrasts={a:comparison(rows,a) for a in ARMS[:-1]})


if __name__=='__main__':
    from argparse import ArgumentParser
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('ledger',type=Path)
    parser.add_argument('--check',type=Path)
    args=parser.parse_args()
    records=json.loads(args.ledger.read_bytes())
    assert len(records)==200
    out=estimate(records)
    if args.check:
        if out!=json.loads(args.check.read_bytes()):
            raise ValueError('Summary mismatch')
        print('Verified',len(records),'dialogues')
    else:
        print(json.dumps(out,indent=2))
