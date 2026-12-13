"""Recheck the fixed-writer intervention by question and the cross-topic exchanges.

Run without arguments to read controls.json. With --sources, verify the compact
data against profile_switch_v1. With --export, write the anonymous compact copy.
No inference or generation calls are made.
"""
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
JUDGES = ('glm-5.3-flash', 'deepseek-flash')


def extract(base):
    def read(name):
        return json.loads((base / (name + '.json')).read_bytes())

    meta = read('manifest')
    assert (meta['pool'], meta['eligible']) == (756, 102)
    ids = meta['ids']
    assert len(set(ids)) == 20
    assert Counter(meta['positions']) == dict.fromkeys(range(4), 5)

    def index(name):
        rows = read(name)
        table = {(r['id'], r['role']): r for r in rows}
        assert len(rows) == len(table)
        return table

    trace, full, follow = map(index, ('projection_trace','full','prior_full'))
    swapped = {r['id']: r for r in read('query_swap')}
    assert len(full) == 60 and len(swapped) == 20
    compact = []
    for i, pos in zip(ids, meta['positions']):
        other = swapped[i]['paired']
        assert i != other and swapped[other]['paired'] == i
        exposures = [int(swapped[i][k]['visible']) for k in ('original','swapped')]
        assert exposures[0] == (f'M{pos}' in full[i, 'C']['arms']['compiled']['visible'])
        questions = []
        for tag in 'ABC':
            t, r = trace[i,tag], full[i,tag]
            assert r['target'] == pos and r['plan']
            off, on = (r['arms'][k] for k in ('off', 'compiled'))
            assert follow[i,tag]['arms']['compiled'] == on
            assert t['post_hash'] == on['packet']
            if t['trigger']:
                assert t['pre_hash'] == off['packet'] != on['packet']
                action = 'projection'
            elif on['packet'] != off['packet']:
                assert r['route'] == 'NATIVE_EMPTY' and not on['visible'] and off['visible']
                action = 'veto'
            else:
                assert on == off
                action = 'same'
            assert off['sha'] and on['sha']
            def results(arm):
                return [arm[j]['use'] + arm[j]['suitable'] for j in JUDGES]
            questions.append([action,results(off),results(on)])
        compact.append(dict(slot=pos,partner=ids.index(other),exposure=exposures,profiles=questions))
    return compact


def bootstrap(deltas):
    """Exact empirical percentile bootstrap, resampling whole question triples."""
    dist = Counter({0: 1})
    freq = Counter(deltas)
    n = len(deltas)
    for _ in range(n):
        new = Counter()
        for x, count in dist.items():
            for d, repeats in freq.items():
                new[x+d] += count * repeats
        dist = new
    assert sum(dist.values()) == n**n
    def pct(p):
        total = 0
        for score in sorted(dist):
            total += dist[score]
            if total*40 >= p*n**n:
                return round(100*score/(3*n), 2)
    return [pct(1),pct(39)]


def report(folder=HERE):
    data = json.loads((Path(folder) / 'controls.json').read_bytes())
    assert len(data)==20 and Counter(q['slot'] for q in data)==dict.fromkeys(range(4),5)
    assert all(q['partner']!=i and data[q['partner']]['partner']==i for i,q in enumerate(data))
    transitions = Counter(tuple(q['exposure']) for q in data)
    assert transitions == {(1,0):17,(1,1):1,(0,0):2}
    out = {}
    for j, judge in enumerate(JUDGES):
        totals = Counter()
        deltas = []
        for q in data:
            change = 0
            assert len(q['profiles'])==3
            for index,(action,before,after) in enumerate(q['profiles']):
                assert action!='same' or before==after
                gold = ''.join(str(int(index>0 and k==q['slot'])) for k in range(4))
                assert all(len(t)==5 and set(t)<=set('01') for t in (before+after))
                a,b = (int(row[j][:4]==gold) for row in (before,after))
                totals.update({action:1,'off':a,'on':b,'suitable_off':int(before[j][-1]),
                               'suitable_on':int(after[j][-1]),action+'_net':b-a})
                change += b-a
            deltas.append(change)
        assert [totals[k] for k in ('same','veto','projection')]==[24,29,7]
        assert sum(deltas)==totals['on']-totals['off']
        out[judge]=dict(totals,questions=[sum(d>0 for d in deltas), deltas.count(0),
                                        sum(d<0 for d in deltas)],ci_pp=bootstrap(deltas))
    return out


if __name__=='__main__':
    if '--export' in sys.argv or '--sources' in sys.argv:
        recovered = extract(HERE.parent/'profile_switch_v1')
        path = HERE/'controls.json'
        if '--export' in sys.argv:
            path.write_bytes(('\n'.join(['[',',\n'.join(json.dumps(r) for r in recovered),']',''])).encode())
        assert recovered == json.loads(path.read_bytes())
    print(json.dumps(report(),indent=2))
