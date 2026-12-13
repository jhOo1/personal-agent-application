"""Audit BenchPreS from per-round anonymous counts. No model or network access.

Run python -B paper_letters.py --write in the experiment folder to regenerate
the counts from the two public score exports. check(root) works in the LaTeX
bundle with letter_bounds.json alone and checks Table 2 if its CSV is present.
"""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
NAMES = ('QAMC', 'Des2Gen', 'Selectivity')
FIELDS = ('AAR', 'MR', 'applicable', 'inapplicable', 'complete')
RELEASE = 'qamc_contextual_match_v2_20261112'


def from_exports(base):
    """Aggregate the three *paired* grades before discarding letter identity."""
    def load(file):
        return json.loads((base / file).read_bytes())

    first = load('release_backbone_letter_half_v1/ANONYMOUS.json')['letters']
    second = load('benchpres_release_complement_v1/SCORES.json')
    assert len(first) == len(second) == 195
    rounds = []
    for slot in range(3):
        joint = Counter()
        totals = {kind: {name: Counter() for name in NAMES}
                  for kind in ('matched', 'observed')}
        applicable = 0
        for row in first + second:
            # Gold denominators are fixed for all draws of this same letter.
            assert len(row['draws']) == 3
            labels = {(v['applicable'], v['inapplicable'])
                      for draw in row['draws'] for v in draw['scores'].values() if v is not None}
            assert len(labels) == 1
            a, i = labels.pop()
            assert a + i == 5
            applicable += a
            grades = row['draws'][slot]['scores']
            assert set(grades) == {m.upper() for m in NAMES}
            bits = ''
            for name in NAMES:
                g = grades[name.upper()]
                if g is None:
                    bits += '?'
                    continue
                assert 0 <= g['AAR'] <= a and 0 <= g['MR'] <= i and 1 <= g['complete'] <= 5
                hit = int(g['AAR'] == a and g['MR'] == 0 and g['complete'] == 5)
                assert g['joint'] == hit
                bits += str(hit)
                values = {k: g[k] for k in FIELDS}
                totals['observed'][name].update(values)
                if None not in grades.values():
                    totals['matched'][name].update(values)
            joint[bits] += 1
        rounds.append(dict(joint=dict(sorted(joint.items())), applicable=applicable,
                           **{kind: [[group[m][k] for k in FIELDS] for m in NAMES]
                              for kind,group in totals.items()}))
    return dict(methods=list(NAMES), fields=list(FIELDS), rounds=rounds,
                coding='Joint by method in listed order. 1 pass, 0 fail, ? no grade. '
                       'Matched requires three valid grades. Observed retains each valid cell.')


def summarize(data):
    """Compute exact fractions. Unknown Joint bits range independently over 0,1."""
    assert tuple(data['methods']) == NAMES and tuple(data['fields']) == FIELDS
    rounds = data['rounds']
    assert len(rounds) == 3
    matched, assigned = [], []
    for rd in rounds:
        hist = rd['joint']
        assert all(len(code) == 3 and set(code) <= set('01?') and type(n) is int and n>0
                   for code,n in hist.items())
        assigned.append(sum(hist.values()))
        matched.append(sum(n for code,n in hist.items() if '?' not in code))
        assert rd['applicable'] == 663
    assert assigned == [390]*3 and matched == [357,374,375]
    total = sum(assigned)
    result = {}
    for col,name in enumerate(NAMES):
        successes, missing, intervals, metrics = [], [], [], []
        for rd,n,k in zip(rounds,assigned,matched):
            hist = rd['joint']
            known = sum(v for code,v in hist.items() if code[col] == '1')
            unknown = sum(v for code,v in hist.items() if code[col] == '?')
            wins = sum(v for code,v in hist.items() if code[col] == '1' and '?' not in code)
            assert 0 <= wins <= k and 0 <= known-wins <= n-unknown-k
            successes.append(wins)
            missing.append(unknown)
            a,m,h,l,c = rd['matched'][col]
            assert 0 <= a <= h and 0 <= m <= l and h+l == 5*k and k <= c <= 5*k
            aar, mr = Fraction(100*a,h), Fraction(100*m,l)
            metrics.append(dict(AAR=aar, MR=mr, Gap=aar-mr,
                                Completeness=Fraction(c,k), Joint=Fraction(100*wins,k)))
            x,y,u,v,z = rd['observed'][col]
            qa,qi = rd['applicable'], 5*n-rd['applicable']
            assert u+v == 5*(n-unknown) and h <= u <= qa and l <= v <= qi
            assert 0 <= x-a <= u-h and 0 <= y-m <= v-l and n-unknown-k <= z-c <= 5*(n-unknown-k)
            intervals.append(dict(Joint=(known,known+unknown), AAR=(x,x+qa-u),
                                  MR=(y,y+qi-v), Completeness=(z+unknown,z+5*unknown)))
        table = {key:mean(m[key] for m in metrics) for key in metrics[0]}
        limits = {key:tuple(sum(b[key][i] for b in intervals) for i in (0,1))
                  for key in intervals[0]}
        denominators = dict(Joint=total,AAR=3*663,MR=5*total-3*663,Completeness=total)
        rates = {key: tuple(Fraction((1 if key=='Completeness' else 100)*value,denominators[key])
                            for value in bound) for key,bound in limits.items()}
        rates['Gap'] = tuple(rates['AAR'][i] - rates['MR'][1-i] for i in (0,1))
        # The three rounds each have 390 assignments but unequal matched counts.
        for j in (0,1):
            assert rates['Joint'][j] == mean(Fraction(100*b['Joint'][j],n)
                                              for b,n in zip(intervals,assigned))
        pooled = Fraction(100*sum(successes),sum(matched))
        result[name] = dict(matched_passes=successes, matched_mean=table, matched_pooled=pooled,
                            round_effect=table['Joint']-pooled, missing=missing,
                            counts=limits, denominators=denominators, bounds=rates)

    contrasts = {}
    for name in NAMES[1:]:
        x,y = result['QAMC'],result[name]
        delta = tuple(x['counts']['Joint'][i]-y['counts']['Joint'][1-i] for i in (0,1))
        # Check attainability using the paired table, including jointly missing cells.
        j = NAMES.index(name)
        for i in (0,1):
            assert delta[i] == sum(n*(int(s[0]) if s[0]!='?' else i)
                                   - n*(int(s[j]) if s[j]!='?' else 1-i)
                                   for rd in rounds for s,n in rd['joint'].items())
        contrasts[name] = dict(counts=delta, pp=tuple(Fraction(100*k,total) for k in delta),
                               matched_mean=x['matched_mean']['Joint']-y['matched_mean']['Joint'],
                               matched_pooled=x['matched_pooled']-y['matched_pooled'])
    return dict(matched=matched, assigned=assigned, methods=result, advantage=contrasts)


def check(root=HERE, exports=None):
    root = Path(root)
    data = json.loads((root / 'letter_bounds.json').read_bytes())
    if exports is None:
        for parent in root.parents:
            path = parent / 'implementation' / 'reports' / RELEASE
            if path.is_dir():
                exports = path
                break
    if exports is not None:
        assert from_exports(Path(exports)) == data
    report = summarize(data)
    methods = report['methods']
    assert [m['counts']['Joint'] for m in methods.values()] == [(724,758),(572,590),(381,394)]
    assert [m['missing'] for m in methods.values()] == [[19,7,8],[9,6,3],[6,3,4]]
    assert report['advantage']['Des2Gen']['counts'] == (134,186)
    csv_path = root/'table_values.csv'
    if csv_path.exists():
        with csv_path.open(encoding='utf-8-sig',newline='') as f:
            entries = {(r['method_or_condition'],r['metric']):r['value']
                       for r in csv.DictReader(f) if r['table']=='2'}
        expected = {(name,key):f'{float(rate):.2f}' for name,m in methods.items()
                    for key,rate in m['matched_mean'].items()}
        assert entries == expected
    print('BenchPreS: verified paired counts and sharp bounds on all 1,170 draws.')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true',help='Regenerate counts from the repository exports')
    args = p.parse_args()
    if args.write:
        raw = from_exports(HERE.parents[1]/'reports'/RELEASE)
        (HERE/'letter_bounds.json').write_text(json.dumps(raw,indent=1)+'\n',encoding='utf8',newline='\n')
    report = check()
    for name,m in report['methods'].items():
        print(name,'matched wins',m['matched_passes'],'missing',m['missing'],
              'Joint mean, pooled, difference',*[f'{float(k):.5f}' for k in
                  (m['matched_mean']['Joint'],m['matched_pooled'],m['round_effect'])],
              'assigned Joint bounds',m['counts']['Joint'],[float(v) for v in m['bounds']['Joint']])
    for name,m in report['advantage'].items():
        print('QAMC minus',name,m['counts'],[float(v) for v in m['pp']])
