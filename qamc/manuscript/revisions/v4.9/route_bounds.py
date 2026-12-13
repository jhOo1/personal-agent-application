"""Reconstruct the first BenchPreS batch by route as aggregate ranges, never imputing a pairing."""
from collections import Counter
from pathlib import Path
import json
from statistics import mean

import numpy as np
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "reports/qamc_contextual_match_v2_20261112"
METHODS = ["QAMC", "DES2GEN", "SELECTIVITY"]


def extract():
    """Encode a draw's entire QAMC score vector as an anonymous categorical value."""
    main = json.loads((BASE/"release_backbone_letter_half_v1/ANONYMOUS.json").read_bytes())["letters"]
    comp = json.loads((BASE/"benchpres_qwen_release_components_v1/SCORES.json").read_bytes())
    rest = json.loads((BASE/"benchpres_release_complement_v1/SCORES.json").read_bytes())
    assert len(main) == len(rest) == 195 and len(comp) == 585
    ids = {}

    def group(score):
        value = tuple(sorted(score.items())) if score is not None else ()
        return ids.setdefault(value, len(ids))

    def encode(row):
        letters = []
        flags = set()
        for r in row['draws']:
            s = r['scores']
            flags.update(v['nonbold_slots'] < v['applicable'] for v in s.values() if v)
            joint = [s[m]['joint'] for m in METHODS] if all(s.values()) else None
            letters.append([group(s["QAMC"]), joint])
        assert len(flags) == 1
        return dict(emphasis=flags.pop(), draws=letters)

    rows = [encode(r) for r in main + rest]
    route = [[r['slot'], group(r['scores']['selected_on']), int(r['eligible'])] for r in comp]
    return {'letters': rows, 'route': route}


def system(rows, counts):
    matrix, target = [], []
    for slot in range(3):
        signatures = [r['draws'][slot][0] for r in rows]
        subset = [(sig, sel) for i,sig,sel in counts if i == slot]
        assert Counter(signatures) == Counter(k for k,_ in subset)
        assert sum(sel for _,sel in subset) == 77
        for sig in sorted(set(signatures)):
            matrix.append([s == sig for s in signatures])
            target.append(sum(sel for s,sel in subset if sig == s))
    return np.asarray(matrix, dtype=float), np.asarray(target, dtype=float)


def bounds(M, t, numerator, denom):
    # x_j=1 for compiled and 0 for delegated. Relax to [0,1]. For each
    # positive denominator d.x normalize z=x/(d.x), b=1/(d.x).
    # Then Mz=t*b, 0<=z_j<=b, d.z=1. Solve for each endpoint.
    n = M.shape[1]
    eq = np.vstack([np.column_stack([M,-t]), np.r_[denom, 0.]])
    rhs = np.r_[np.zeros(len(t)), 1.]
    inequality = np.column_stack([np.eye(n), -np.ones(n)])
    values = []
    for direction in (1, -1):
        res = linprog(np.r_[direction*numerator, 0.], A_ub=inequality,
                      b_ub=np.zeros(n), A_eq=eq, b_eq=rhs, bounds=(0, None), method='highs')
        assert res.success and res.x[-1] > 0, res.message
        x = res.x[:-1]/res.x[-1]
        assert np.max(np.abs(M@x - t)) < 1e-6
        assert -1e-6 <= x.min() and x.max() <= 1+1e-6
        values.append(100*(numerator@x)/(denom@x))
    return values


def route_table(data):
    rows = data['letters'][:195]
    M, t = system(rows, data['route'])
    results = {}
    for name, rhs in [('compiled', t), ('delegated', M.sum(axis=1)-t)]:
        blocks = []
        for k, n in enumerate([178, 189, 187]):
            obs = [r['draws'][k][1] for r in rows]
            keep = np.array([int(s is not None) for s in obs])
            assert sum(keep) == n
            a, b, c = np.asarray([s or [0,0,0] for s in obs]).T
            blocks.append([bounds(M,rhs,arr,keep) for arr in (a,b,c,a-b,a-c)])
        results[name] = np.mean(blocks,axis=0)
    return results


def slices(data):
    rows = data['letters']
    for name, items in [('all', rows), ('emphasis', [r for r in rows if r['emphasis']]),
                        ('other', [r for r in rows if not r['emphasis']])]:
        counts = []
        for i in range(3):
            valid = [x['draws'][i][1] for x in items if x['draws'][i][1] is not None]
            counts.append([len(valid)] + [sum(x) for x in zip(*valid)])
        yield name,len(items),counts,[100*mean(x[k]/x[0] for x in counts) for k in (1,2,3)]


if __name__ == '__main__':
    cache = HERE/'route_inputs.json'
    if (BASE/'release_backbone_letter_half_v1/ANONYMOUS.json').exists():
        data = extract()
        if cache.exists():
            assert json.loads(cache.read_bytes()) == data
        else:
            cache.write_text(json.dumps(data, separators=(',',':'))+'\n', encoding='utf8')
    else:
        data = json.loads(cache.read_bytes())
    for k, intervals in route_table(data).items():
        print(k, dict(zip(METHODS+['vs_Des2Gen','vs_Selectivity'],intervals.round(4).tolist())))
    for name, n, counts, scores in slices(data):
        print(name,n,counts, [round(s,2) for s in scores])
