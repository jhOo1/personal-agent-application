"""Which pairs beat the best common draft throughout grader disagreement?"""
from itertools import product
from pathlib import Path
import json

import limits
import pools

HERE = Path(__file__).resolve().parent
POLICIES = ('full', 'prior', 'records', 'compiled')


def candidates(delivery, arms):
    """Keep text aliases, including those shared by two policies or with Empty."""
    e = delivery['empty'][0]
    native = {delivery[a] for a in arms}
    own = set(product(*({delivery[a][i] for a in arms} for i in range(2))))
    single = set()
    for arm in arms:
        single.update(product({e, *delivery[arm]}, repeat=2))
    return native, own, single


def contrasts(row, arms=POLICIES, exhaustive=False):
    delivery, scores = limits._validate(row)
    low, high = limits._endpoints(scores, False)
    # Missing deliveries are represented by a fixed zero row. Adding this row
    # cannot help the pooled optimum, and the observed Empty always exists.
    e = delivery['empty'][0]
    assert e < len(scores)
    pool = sorted({e} | {y for a in arms for y in delivery[a]})
    original, own, single = candidates(delivery, arms)
    subsets = {'any': set(product(pool, repeat=2)), 'own': own,
               'one': single, 'native': original, 'first': {delivery[arms[0]]}}
    if arms == POLICIES:
        for a in arms:
            subsets[a] = {delivery[a]}
            subsets['omit_'+a] = candidates(delivery, [b for b in arms if b != a])[1]

    # For fixed common alternative y, raising its two ratings and lowering all
    # other ratings minimizes every difference simultaneously. Shared cells cancel.
    def diff(d, y):
        return sum(low[t][i]-high[y][i] for i,t in enumerate(d) if t != y)
    R = {d: [diff(d, y) for y in pool] for d in subsets['any']}
    fixed = {k:max(min(R[d]) for d in pairs) for k,pairs in subsets.items()}
    adaptive = {k:min(max(R[d][j] for d in pairs) for j in range(len(pool)))
                for k,pairs in subsets.items()}
    assert all(fixed[k] <= adaptive[k] for k in subsets)
    assert adaptive['any'] >= adaptive['one'] >= adaptive['native']
    assert fixed['any'] >= fixed['own'] >= fixed['native']
    top = [max(low[t][i] for t in pool) for i in (0,1)]
    assert adaptive['any'] == min(sum(max(0, top[i]-high[y][i]) for i in (0,1))
                                  for y in pool)

    # Each discovery test is against the same no-history draft.
    gain = [[low[y][i]-high[e][i] for i in (0,1)] for y in pool if y != e]
    shared = max([0]+[sum(x) for x in gain])
    pareto = any(min(x) >= 0 and max(x)>0 for x in gain)
    assert not pareto or shared>0

    # Optional independent check over all endpoint boards, using only the
    # selected pool. Endpoint checks complement the proof for the full interval.
    checked = 0
    if exhaustive:
        lo = [low[t] for t in pool]
        hi = [high[t] for t in pool]
        worst = {d:float('inf') for d in R}
        post = {k:float('inf') for k in subsets}
        minimum = float('inf')
        for points in limits._exhaustive(lo, hi):
            checked += 1
            v = dict(zip(pool,points))
            s = max(map(sum,points))
            minimum = min(minimum,s-sum(v[e]))
            board = {(a,b):v[a][0]+v[b][1]-s for a,b in R}
            worst = {d:min(worst[d], x) for d,x in board.items()}
            post = {k:min(post[k],max(board[d] for d in D)) for k,D in subsets.items()}
        assert {k:max(worst[d] for d in D) for k,D in subsets.items()} == fixed
        assert post == adaptive and minimum == shared
    return dict(fixed=fixed, adaptive=adaptive, shared=shared, pareto=pareto,
                checked=checked)


def report(exhaustive=False):
    _, rows = pools.read()
    extension = json.loads((HERE/'ledger.json').read_bytes())
    assert len(rows)==len(extension)==24
    panels = {'common': [contrasts(q, exhaustive=exhaustive) for q in rows]}
    for a,b in [('compiled','full'),('full','compiled')]:
        for t in (a,b):
            panels[a+'+'+t] = [contrasts(q,(a,t+'2'),exhaustive) for q in extension]
    return panels


def positive(panel, key, order='fixed'):
    return {i for i,r in enumerate(panel) if r[order][key]>0}


def verify_requests():
    """Link local input IDs and deduplicated output IDs, without disclosing text."""
    inputs = json.loads((HERE/'advice_inputs.json').read_bytes())['questions']
    first = pools.read()[1]
    extra = json.loads((HERE/'ledger.json').read_bytes())
    assert len(inputs)==len(first)==len(extra)==24
    different = {arm:0 for arm in ('compiled','full')}
    requests = []
    for idx, (keys, orig, repeat) in enumerate(zip(inputs,first,extra)):
        a, b = {}, {}
        for person in (0,1):
            req = keys['profiles'][person]['request']
            used = orig['profiles'][person]['delivery']
            later = repeat['profiles'][person]['delivery']
            for name,text in used.items():
                if text is None:
                    assert req[name] is None
                    continue
                assert a.setdefault(req[name],text)==text
                assert b.setdefault(text,req[name])==req[name]
            for name in different:
                assert req[name]==req[name+'2']
                different[name] += int(later[name]!=later[name+'2'])
            if idx in (2,5,7,20):
                assert req['full']!=req['compiled']
        assert set(b)==set(range(len(orig['scores'])))
        requests.append(len(a))
    assert sum(requests)==156
    assert different=={'compiled':48,'full':48}


def check(panels):
    verify_requests()
    common = panels['common']
    shareable = {i for i,r in enumerate(common) if r['shared']>0}
    assert len(shareable)==13 and sum(r['pareto'] for r in common)==12
    separate = positive(common, 'any', 'adaptive')
    assert len(separate)==8 and len(separate & shareable)==6
    assert sum(common[i]['pareto'] for i in separate)==5
    assert positive(common,'own') == separate
    assert all(common[i]['fixed']['own']==.5 for i in separate)
    assert sum(r['adaptive']['any'] for r in common)==4
    assert positive(common,'one','adaptive') == positive(common,'native')
    assert separate - positive(common,'one','adaptive') == {2,5,7,20}
    assert len(positive(common,'compiled'))==3
    assert len(positive(common,'full'))==4
    assert [len(positive(common,'omit_'+a)) for a in POLICIES]==[7,6,8,7]
    assert sum(r['shared'] for r in common)==8
    # Chengdu: either of the first user's two equivalent drafts, and the
    # second user's Compiled draft. Reusing a draft retains its score.
    q=pools.read()[1][20]
    d,raw=limits._validate(q)
    assert d['prior'][0]==d['records'][0]
    winner=(d['prior'][0],d['compiled'][1])
    lo,hi=limits._endpoints(raw,False)
    assert lo[winner[0]]==hi[winner[0]]==(1,0)
    assert lo[winner[1]]==(0,.5) and hi[winner[1]]==(.5,1)
    margins=[sum(lo[t][i]-hi[y][i] for i,t in enumerate(winner) if t!=y)
             for y in range(len(raw))]
    assert min(margins)==.5 and common[20]['adaptive']['one']==0
    assert common[20]['fixed']['omit_compiled']<=0
    raw, recovered = pools.read()
    original = [contrasts(q) for q in raw]
    assert positive(original,'any','adaptive')==positive(original,'own')==separate
    assert positive(original,'one','adaptive')==positive(common,'native')
    assert sum(x['pareto'] for x in original)==12
    for q in recovered:
        for scores in q['scores']:
            for judge in scores:
                judge[:]=[2 if t==2 else 0 for t in judge]
    strict = [contrasts(q) for q in recovered]
    assert len(positive(strict,'any','adaptive'))==5
    assert len(positive(strict,'one','adaptive'))==3
    # Widen all cells with a first-line exception to the entire utility scale.
    for q in raw:
        for scores in q['scores']:
            for i in (0,1):
                if scores[0][i] is None:
                    scores[0][i],scores[1][i]=0,2
    widened = [contrasts(q) for q in raw]
    assert len(positive(widened,'any','adaptive'))==4
    assert len(positive(widened,'own'))==3
    assert len(positive(widened,'one','adaptive'))==1
    expected = {'compiled+compiled':3, 'compiled+full':7, 'full+full':6, 'full+compiled':5}
    for name, count in expected.items():
        assert len(positive(panels[name],'any','adaptive'))==count


if __name__ == '__main__':
    panels = report(exhaustive=True)
    check(panels)
    for name,p in panels.items():
        print(name, 'endpoint boards',sum(x['checked'] for x in p))
        for k in p[0]['fixed']:
            print(k,'fixed',len(positive(p,k)),'adaptive',len(positive(p,k,'adaptive')))
