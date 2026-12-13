"""Reproduce all paired comparisons offline from the anonymous rating matrices."""
import argparse
from collections import Counter
from pathlib import Path
from random import Random
import json

import limits

HERE = Path(__file__).resolve().parent
ARMS = ('empty', 'full', 'prior', 'records', 'compiled')
GRADERS = ('GLM', 'DeepSeek', 'lower')


def anon(data):
    if len(data) != 24 or len({d.get('item', i) for i, d in enumerate(data)}) != 24:
        raise ValueError('Expected 24 different registered questions')
    rows = []
    for q in data:
        if len(q['scores']) > 9:
            raise ValueError('Unexpected extra candidates')
        safe = dict(profiles=[dict(delivery={a:p['delivery'][a] for a in ARMS})
                              for p in q['profiles']], scores=q['scores'])
        limits._validate(safe)
        rows.append(safe)
    return rows


def point(q, grade, strict):
    deliveries, scores = limits._validate(q)

    def score(cell):
        vals = [int(v == 2) if strict else (v or 0)/2 for v in cell]
        return min(vals) if grade == 2 else vals[grade]

    u = [tuple(map(score, zip(*text))) for text in scores] + [(0, 0)]
    x = limits._point(u, deliveries)
    b, s, p = (x['common'][k] for k in ('B', 'S', 'P'))
    assert b <= s <= p <= 2
    assert p-s == min(sum(max(col) - y[j] for j, col in enumerate(zip(*u))) for y in u)
    for a, arm in x['arms'].items():
        left, right = deliveries[a]
        arm['swapped'] = u[left][1]+u[right][0]
        arm['A-swap'] = arm['A']-arm['swapped']
        arm['A=S'] = int(arm['A'] == s)
        arm['P-A'] = p-arm['A']
        arm['A-S_local'] = arm['A']-arm['restricted']['S']
        assert arm['P-A'] >= 0 and arm['A']-b == (s-b)+(p-s)-arm['P-A']
    return x


def bootstrap(points, indices):
    """95% percentile interval over paired question totals, with common resamples."""
    totals = limits._combine(points, sum)
    cols = {k:[x['common'][k] for x in points] for k in ('P-S', 'S-B')}
    for a in ARMS[1:]:
        for k in ('A-S', 'A-swap', 'A-B'):
            cols[a+' '+k] = [x['arms'][a][k] for x in points]
        if a != 'compiled':
            cols['compiled-'+a] = [x['compiled_minus'][a] for x in points]
    ci = {}
    for k, xs in cols.items():
        ts = sorted(sum(xs[i] for i in draw) for draw in indices)
        ci[k] = [ts[249], ts[9749]]
    totals['intervals'] = ci
    return totals


def analyze(rows):
    bounds = limits.report(rows)
    rng = Random(47024)
    draws = [rng.choices(range(24), k=24) for _ in range(10000)]
    result = dict(coverage=bounds.pop('coverage'), bounds=bounds)
    result['coverage']['pool_sizes'] = dict(sorted(Counter(len(q['scores']) for q in rows).items()))
    for scale in ('graded', 'strict'):
        result[scale] = {}
        for j, name in enumerate(GRADERS):
            panel = [point(q, j, scale=='strict') for q in rows]
            x = bootstrap(panel, draws)
            for k, v in x['common'].items():
                lo, hi = bounds[scale]['common'][k]
                assert lo <= v <= hi
            result[scale][name] = x
    return result


def render(t):
    c = t['coverage']
    lines = ['# When does separate advice improve on one shared text?', '',
             'The 24 questions each carry two profiles. Totals use 48 profile assignments. '
             'The common pool contains Empty and the two outputs of each method, deduplicated within question. '
             'B uses Empty, S chooses one shared text, P chooses separately, A evaluates actual deliveries. '
             'The maxima use the measured grades. They are diagnostics of this finite pool.', '',
             f"Across {c['texts']} texts, each judge has {c['cells_per_judge']} rating cells. "
             f"Missing grades in GLM and DeepSeek order are {c['missing']}. The two judges disagree on "
             f"{c['disputed']} observed cells. Undelivered profile assignments by arm are " +
             ', '.join(f'{a} {v}' for a, v in c['undelivered'].items()) + '.', '',
             'The lower score takes the minimum per text and profile before computing maxima. '
             'The graded scale gives half credit for partial suitability. Strict gives credit only for full suitability. '
             'Brackets give 95% paired percentile bootstrap intervals in total score units over 10,000 resamples of '
             'whole questions with seed 47024. Each local pool uses only Empty and the two outputs of that method.']
    for scale in ('graded','strict'):
        for name,x in t[scale].items():
            b = x['common']
            ci = x['intervals']
            lines += ['', f'## {name} on the {scale} scale', '',
                      f"B {b['B']:g}, S {b['S']:g}, P {b['P']:g}. S−B {b['S-B']:g} {ci['S-B']}. "
                      f"P−S {b['P-S']:g} {ci['P-S']} across {b['P>S']} questions with a positive gap.", '',
                      '|Method|A|A−S|Above / equal / below S|Compiled minus method|Swapped|Local S / P|',
                      '|---|---:|---:|---:|---:|---:|---:|']
            for a,v in x['arms'].items():
                diff = '—' if a=='compiled' else f"{x['compiled_minus'][a]:+g} {ci['compiled-'+a]}"
                local = v['restricted']
                lines.append(f"|{a}|{v['A']:g}|{v['A-S']:+g} {ci[a+' A-S']}|"
                             f"{v['A>S']} / {v['A=S']} / {v['A<S']}|{diff}|{v['swapped']:g}|"
                             f"{local['S']:g} / {local['P']:g}|")
    lines += ['', '## Sensitivity to disputed cells', '',
              'Each range allows either observed score to resolve each disputed cell. '
              'Endpoints for different metrics may require different resolutions. See LIMITS.md.']
    for scale,b in t['bounds'].items():
        lines += ['', f"* {scale} S−B {b['common']['S-B']}, P−S {b['common']['P-S']}, "
                  f"Compiled A−S {b['arms']['compiled']['A-S']}."]
    return '\n'.join(lines)+'\n'


def encoded(data):
    return (json.dumps(data, separators=(',',':'))+'\n').encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=HERE/'ratings.json')
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    rows = anon(json.loads(args.input.read_bytes()))
    answer = analyze(rows)
    doc = render(answer)
    for name, buf in [('ratings.json', encoded(rows)), ('outcomes.json', encoded(answer)),
                      ('RESULTS.md', doc.encode())]:
        path = HERE/name
        if args.save:
            path.write_bytes(buf)
        elif path.exists() and path.read_bytes().replace(b'\r\n', b'\n') != buf:
            raise ValueError('Release mismatch in '+name)
    print(doc)
