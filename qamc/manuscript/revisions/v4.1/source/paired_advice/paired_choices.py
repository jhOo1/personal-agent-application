"""Independent grading panels for the two-recipient comparisons. No model access."""
from itertools import product
import json
from pathlib import Path

import limits
import pools
from choice_witness import POLICIES, contrasts

HERE = Path(__file__).resolve().parent
EXPANSIONS = (("compiled","compiled2"),("compiled","full2"),
              ("full","full2"),("full","compiled2"))


def compare(q, arms):
    delivery,scores = limits._validate(q)
    empty = delivery['empty']
    candidates = set(empty)
    one = set()
    for a in arms:
        drafts = set(delivery[a]+empty)
        candidates.update(drafts)
        one.update(product(drafts,repeat=2))
    both = set(product(candidates,repeat=2))
    panels = []
    for j in range(2):
        grades = [tuple((v or 0)/2 for v in t[j]) for t in scores] + [(0,0)]
        shared = max(sum(grades[t]) for t in candidates)
        def margin(d):
            return grades[d[0]][0]+grades[d[1]][1]-shared
        wins = {pair for pair in product(candidates,repeat=2) if margin(pair)>0}
        both &= wins
        panels.append(dict(shared=shared,any=bool(wins),one=bool(wins&one),
                           margins={a:margin(delivery[a]) for a in arms}))
    box = contrasts(q,arms)
    assert (box['fixed']['any']>0) <= bool(both)
    assert (box['fixed']['one']>0) <= bool(both&one)
    return dict(panels=panels,both=bool(both),one=bool(both&one),
                own={k:delivery[k] in both for k in arms},
                fixed=box['fixed']['any']>0, fixed_one=box['fixed']['one']>0)


def counts(panel):
    singles = [tuple(sum(q['panels'][j][key] for q in panel) for key in ('any','one'))
               for j in range(2)]
    return singles + [(sum(q[a] for q in panel),sum(q[b] for q in panel))
                      for a,b in [('both','one'),('fixed','fixed_one')]]


def combined(original, extension, identifiers):
    """Merge the two local text dictionaries. Give credit for all equal inputs."""
    a,s = limits._validate(original)
    b,new = limits._validate(extension)
    lookup = {b[k][i]:a[k][i] for k in ('empty','compiled','full') for i in (0,1)}
    scores = list(s)
    for idx,text in enumerate(new):
        if idx not in lookup:
            lookup[idx]=len(scores)
            scores.append(text)
        assert scores[lookup[idx]]==text
    assert len(scores)==len(s)+4
    alternate = {k:tuple(lookup[x] for x in b[k]) for k in ('compiled2','full2')}
    keys = [p['request'] for p in identifiers['profiles']]
    # Preserve the zero option for an undelivered slot after merging.
    data = {k:tuple(y if y<len(s) else len(scores) for y in pair) for k,pair in a.items()}
    data.update(alternate)
    lo,hi = limits._endpoints(scores,False)
    pool = range(len(scores))
    def margin(pair):
        return min(sum(lo[t][i]-hi[y][i] for i,t in enumerate(pair) if y!=t)
                   for y in pool)
    def eligible(k):
        ids={side[x] for side in keys for x in ('empty',k)}
        return {pair[i] for arm,pair in data.items() for i in (0,1) if keys[i][arm] in ids}
    unrestricted=max(margin(pair) for pair in product(pool,repeat=2))
    single=max(margin(pair) for k in POLICIES for pair in product(eligible(k),repeat=2))
    return unrestricted>0,single>0


def reunion(question):
    """Generate the worked example from both original grading matrices."""
    delivery,s=limits._validate(question)
    assert delivery['prior']==delivery['records']
    assert len(s)==7
    order=[('Empty','Either',delivery['empty'][0])]
    for arm,name in [('full','Full'),('prior','Prior Drive or Records'),('compiled','Compiled')]:
        order.extend((name,label,delivery[arm][i]) for i,label in enumerate(('Step-free','Quiet')))
    assert len(set(i for _,_,i in order))==7
    lo,hi=limits._endpoints(s,False)
    pair=delivery['prior'][0],delivery['compiled'][1]
    lines=[]
    for name,label,y in order:
        margin=sum(lo[x][i]-hi[y][i] for i,x in enumerate(pair) if x!=y)
        values=[v/2 for grades in s[y] for v in grades]+[margin]
        prefix=r'\rowcolor{band}' if y in pair else ''
        lines.append(prefix+' & '.join([name,label]+[f'{v:g}' for v in values])+r'\\')
    return '\n'.join(lines)+'\n'


def check():
    original=pools.read()[1]
    follow=json.loads((HERE/'ledger.json').read_bytes())
    ids=json.loads((HERE/'advice_inputs.json').read_bytes())['questions']
    assert len(original)==len(follow)==len(ids)==24
    common=[compare(q,POLICIES) for q in original]
    assert counts(common)==[(11,11),(14,13),(8,6),(8,4)]
    assert {i for i,r in enumerate(common) if r['both'] and not r['one']}=={5,20}
    assert [sum(r['own'][k] for r in common) for k in POLICIES]==[6,3,4,3]
    assert all(v['own']['full']==v['one'] for v in common)
    left,right=common[20]['panels']
    assert [v['shared'] for v in (left,right)]==[1.5,1]
    assert [v['margins']['compiled'] for v in (left,right)]==[.5,0]
    assert [v['margins']['prior'] for v in (left,right)]==[0,.5]
    results={arms:counts([compare(q,arms) for q in follow]) for arms in EXPANSIONS}
    assert [t[2] for t in results.values()]==[(4,4),(8,6),(7,6),(6,6)]
    joined=[combined(*args) for args in zip(original,follow,ids)]
    assert sum(p[0] for p in joined)==6
    assert {i for i,p in enumerate(joined) if p[0] and not p[1]}=={7,20}
    return counts(common),results,reunion(original[20])


if __name__=='__main__':
    common,results,example=check()
    print('All pairs and single-source pairs. GLM, DeepSeek, joint, interval')
    print('Original',common)
    for arms,tally in results.items():
        print(arms,tally)
    print(example)
