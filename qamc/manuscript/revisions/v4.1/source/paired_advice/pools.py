"""Hold candidate slots fixed. Evaluate both parsers on all arms and questions."""
from pathlib import Path
import json
from random import Random
from collections import Counter
import results
import leading_line
import cross_eval
import certificate

HERE = Path(__file__).resolve().parent


def total_interval(xs, draws):
    vals=sorted(sum(xs[i] for i in indices) for indices in draws)
    return [sum(xs),vals[249],vals[9749]]


def compare(rows, strict, j, draws):
    sample=[results.point(q,j,strict) for q in rows]
    out={}
    for arm in results.ARMS[1:]:
        arms=[p['arms'][arm] for p in sample]
        out[arm]=dict(
            S=sum(a['restricted']['S'] for a in arms),
            P=sum(a['restricted']['P'] for a in arms),
            A=sum(a['A'] for a in arms),
            actual_minus_shared=total_interval([a['A-S_local'] for a in arms],draws),
            assignment_gap=total_interval([a['restricted']['P']-a['A'] for a in arms],draws),
            expansion_gain=total_interval([p['common']['P']-a['restricted']['P']
                                           for p,a in zip(sample,arms)],draws))
        for r,p in zip(arms,sample):
            assert p['common']['B'] <= r['restricted']['S'] <= p['common']['S']
            assert r['A'] <= r['restricted']['P'] <= p['common']['P']
    return out


def read():
    baseline=json.loads((HERE/'ratings.json').read_bytes())
    diff=json.loads((HERE/'first_lines.json').read_bytes())
    augmented=leading_line.apply(baseline,diff)
    assert len(diff)==34 and Counter(e[-1] for e in diff)=={0:3,1:30,2:1}
    return baseline,augmented


def evaluate(rows):
    rng=Random(47024)
    draws=[rng.choices(range(24), k=24) for _ in range(10000)]
    return {k:{g:compare(rows,strict,j,draws) for j,g in enumerate(results.GRADERS)}
            for k,strict in [('graded',False),('strict',True)]}


def ledger(rows):
    d={}
    for arm in results.ARMS[1:]:
        sizes=Counter()
        for row in rows:
            a,b=(p['delivery'] for p in row['profiles'])
            ids=[a['empty'],a[arm],b[arm]]
            sizes[len(set(ids)-{None})]+=1
        d[arm]=dict(sorted(sizes.items()))
    return d


if __name__=='__main__':
    primary, corrected=read()
    report=dict(distinct=ledger(primary))
    for name,rows in [('single_digit',primary), ('first_line',corrected)]:
        report[name]=dict(pools=evaluate(rows), bounds=certificate.report(rows),
                          exchange=cross_eval.report(rows), scores=results.analyze(rows))
        assert report['distinct']==ledger(rows)
    print(json.dumps(report, indent=1))
