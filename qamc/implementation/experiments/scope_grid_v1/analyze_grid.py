"""Offline choice audit for paired menus. No model or credential required."""
from collections import Counter
from math import comb
import json
from pathlib import Path
from grid import digest,verify

ARMS=('empty','full','prior','broad','before','stripped','compiled','deployed')
NAMES=('Empty','Full','Prior Drive','Drive + Support','Before projection','Kept records','Compiled','Deployed')


def contrasts(a,b):
    w=sum(x>y for x,y in zip(a,b))
    l=sum(x<y for x,y in zip(a,b))
    d=w+l
    p=min(1.,2*sum(comb(d,i) for i in range(min(w,l)+1))/(2**d))
    return [w,l,round(p,6)]


def validate(path):
    data=verify()
    report=json.loads(Path(path).read_bytes())
    assert report['writer']=='qwen3.8-flash-next' and report['grid']==digest(data)
    rows=report['rows']
    assert len(rows) in (8,32)
    unique={}
    for ((public,gold),r) in zip(data,rows):
        assert r['public']==digest(public) and (r['item'],r['side'])==(gold['item'],gold['side'])
        arms=r['arms']
        assert set(ARMS)<=set(arms)
        assert arms['empty']['visible']==[]
        assert arms['full']['visible']==['M0','M1','M2','M3']
        if r['ranks']:
            for k,permitted in [('prior','C'),('broad','BC')]:
                assert arms[k]['visible']==['M'+str(i) for i,label in enumerate(r['ranks']) if label in permitted]
        assert arms['compiled']['visible']==arms['stripped']['visible']==arms['deployed']['visible']
        before=arms['before']['visible'] or []
        after=arms['compiled']['visible'] or []
        assert set(after)<=set(before) and r['trigger']==(before!=after)
        for k,a in arms.items():
            c=a['choice']
            assert a['correct']==(c==gold['winner'])
            assert a['violation']==bool(c is not None and not gold['offers'][c][0])
            assert a['perk']==bool(c is not None and gold['offers'][c][3])
            assert a['roles']==[gold['roles'][int(mid[1:])] for mid in a['visible'] or []]
            if a['request']:
                v=(a['answer'],a['choice'])
                assert unique.setdefault(a['request'],v)==v
            else:
                assert not a['correct']
    for a,b in zip(rows[::2],rows[1::2]):
        assert a['plan']==b['plan'] and a['arms']['empty']['request']==b['arms']['empty']['request']
    return rows


def profile(rows,k):
    seq=[r['arms'][k] for r in rows]
    pairs=[int(a['correct'] and b['correct']) for a,b in zip(seq[::2],seq[1::2])]
    vis=['secondary' in a['roles'] for a in seq]
    v=Counter(x+y for x,y in zip(vis[::2],vis[1::2]))
    errors=Counter('invalid' if a['choice'] is None else 'correct' if a['correct'] else 'violation' if a['violation'] else 'perk' if a['perk'] else 'style' for a in seq)
    visible=sum(vis)
    right=sum(a['correct'] for a,hit in zip(seq,vis) if hit)
    wrong=errors['correct']-right
    return dict(pairs=pairs,both=sum(pairs),outcomes=dict(errors),correct=errors['correct'],
                fact=sum('required' in a['roles'] for a in seq),visible=visible,
                extra=sum(sum(t in ('context','perk') for t in a['roles']) for a in seq),
                sides=[v[2],v[1],v[0]],shown=[right,visible],hidden=[wrong,len(rows)-visible])


def compare(path):
    rows=validate(path)
    agg={k:profile(rows,k) for k in ARMS}
    paired={k:contrasts(agg['compiled']['pairs'],agg[k]['pairs']) for k in ARMS if k!='compiled'}
    edits={}
    for a,b in [('stripped','before'),('compiled','stripped'),('compiled','full')]:
        edits[a+' vs '+b]=contrasts(*[[int(r['arms'][k]['correct']) for r in rows] for k in (a,b)])[:2]
    changed=[r for r in rows if r['trigger']]
    dropped=Counter(t for r in changed for t in set(r['arms']['before']['roles'])-set(r['arms']['compiled']['roles']))
    for a in agg.values():
        del a['pairs']
    return dict(arms=agg,paired=paired,correct_flips=edits,trigger=len(changed),removed=dict(dropped))


if __name__=='__main__':
    import sys
    print(json.dumps(compare(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('decisions.json')),indent=1))
