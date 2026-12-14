"""Recompute the displayed paired contrasts from anonymous counts with Python 3.11+."""
from collections import Counter
import json
from pathlib import Path
import random
import runpy

import uses47

ROOT = Path(__file__).resolve().parent
EXP = ROOT / 'experiments'
if not EXP.is_dir():
    EXP = ROOT.parents[3] / 'implementation' / 'experiments'


def read(path):
    return json.loads(path.read_bytes())


def projection_summary():
    """Recompute Table 7 and the S1 contrast on all mixed profiles."""
    folder = EXP / 'paired_advice_v1' / 'projection10_qwen_v1'
    grading = runpy.run_path(str(folder / 'check.py'))
    base = read(folder.parent / 'projection10.json')['profiles']
    assert sum(p['positions'] for p in base) == 66
    assert sum(sum(p['removed']) for p in base) == 25
    assert sum(sum(p['references']) for p in base) == 32
    severity = read(folder / 'severity.json')
    assert severity['arms'] == grading['ARMS'] and severity['fields'][0] == 'Judge'
    table = [[], [], []]
    for model, name, discordant, p in (
        (grading['QWEN'], 'projection.json', [2, 0], .5),
        (grading['GLM'], 'projection_glm.json', [1, 1], 1.0),
    ):
        summary = grading['role_scores'](base, model, name)
        paired = summary['joint_minus_records']
        assert paired['whole'][:2] == discordant and paired['exact_p'] == p
        scores = severity['scores'][model]
        assert len(scores) == len(base) and all(len(row) == 3 for row in scores)
        for j, (roles, exact) in enumerate(summary['hits']):
            values = [row[j][0] for row in scores]
            assert all(type(v) is int and 0 <= v <= 5 for v in values)
            table[j].extend([str(roles), str(exact), f'{sum(values)/len(values):.2f}'])

    # Keep the original incomplete ledger immutable. Only one GLM cell is absent.
    rows = read(ROOT / 'uses47.json')
    supplement = read(folder / 'records_glm.json')
    (missing,) = [r for r in rows if r[3][1][2] is None]
    assert supplement['positions'] == missing[0] == 8 and supplement['first'] is None
    missing[3][1][2] = supplement['supplement']
    updated = uses47.report(rows)
    for name, hits in [('Qwen', [34, 27, 27]), ('GLM', [41, 31, 29])]:
        assert updated[name]['n'] == 47 and updated[name]['whole_P_R_C'] == hits
    return table, updated


def letters():
    """Recount letters and same-requirement outcomes, clustered by request."""
    folder = EXP / 'benchpres_recovery_v1'
    data = read(folder / 'results.json')
    grid = read(folder / 'factorial.json')
    assert len(grid) == 3 and all(len(b) == 39 for b in grid)
    outcomes = {'draft': Counter(), 'delivered': Counter(), 'waived': Counter()}
    direct = [0] * 4
    whole = Counter()
    retained = {k: [Counter() for _ in range(39)] for k in ('all', 'O')}
    for i, block in enumerate(grid):
        for q, row in enumerate(block):
            columns = row.split()
            assert len(columns) == 10
            for stage in ('draft', 'delivered'):
                codes = data[stage]['rounds'][i][q].split()[:10]
                assert len(codes) == 10
                for code in codes:
                    assert len(code) == 3 and set(code) <= set('pwf')
                    for j, letter in enumerate(code):
                        outcomes[stage][j] += int(letter == 'p')
                        if stage == 'draft':
                            outcomes['waived'][j] += int(letter in 'pw')
            for token in columns[:4]:
                cells, flags = token.split('.')
                assert len(cells) == 33 and len(flags) == int(cells[2])*3
                for k in range(4):
                    direct[k] += int(cells[8*(k+1)])
                whole[cells[8]+cells[16]] += 1
                for j in range(0, len(flags), 3):
                    kind, a, b = flags[j:j+3]
                    assert kind in ('O', 'B') and {a, b} <= {'0', '1'}
                    retained['all'][q][a+b] += 1
                    if kind == 'O':
                        retained['O'][q][a+b] += 1
    counts = {k: [c[i] for i in range(3)] for k, c in outcomes.items()}
    assert counts == dict(draft=[604, 521, 313], delivered=[631, 521, 313],
                          waived=[653, 556, 374])
    assert direct == [183, 309, 235, 336] and whole == {'11':138,'00':114,'01':171,'10':45}
    print('BenchPreS, QAMC / Des2Gen / Selectivity', counts)
    print('Direct trials, full / selected before and after rendering', direct)
    for label, blocks in retained.items():
        totals = sum(blocks, Counter())
        net = [c['01']-c['10'] for c in blocks]
        n = [c.total() for c in blocks]
        rng = random.Random(47024)
        samples = []
        for _ in range(10000):
            idx = [rng.randrange(len(blocks)) for _ in blocks]
            samples.append(100 * sum(net[i] for i in idx) / sum(n[i] for i in idx))
        samples.sort()
        ci = [round(samples[i], 2) for i in (249, -250)]
        result = (sum(n), totals['01'], totals['10'], round(100*sum(net)/sum(n), 2), ci)
        assert result == {'all': (702,90,35,7.83,[5.27,10.40]),
                          'O': (351,37,20,4.84,[1.14,8.55])}[label]
        print('Retained', label, 'N, gains, losses, difference in points, 95% CI', result)


def main():
    if not __debug__:
        raise SystemExit('Run without -O to enable verification.')
    import evidence
    import mechanism_evidence
    import panels
    results = evidence.refreshed()
    print('Table 1, Qwen and GPT-4.1', results[1])
    print('Table 3, PersistBench', results[3])
    print('Table 4, RPEval', results[5])
    panels.report(ROOT)
    mechanism_evidence.report(ROOT)
    letters()
    rows, controls = projection_summary()
    print('Table 7, no removal / records / both', rows)
    print('S1, prior / records / compiled', {k: v['whole_P_R_C'] for k,v in controls.items()})


if __name__ == '__main__':
    main()
