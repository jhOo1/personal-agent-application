"""Check anonymous paired counts with the standard library. No model calls."""
from collections import Counter
import json
from math import comb
from pathlib import Path


HERE = Path(__file__).resolve().parent
QWEN = 'qwen3.8-flash-next'
GLM = 'glm-5.3-flash'
DEEPSEEK = 'deepseek-flash'
ARMS = ['double', 'restored', 'writer']


def load(name):
    return json.loads((HERE / name).read_bytes())


def totals(columns):
    return [sum(v) for v in zip(*columns, strict=True)]


def comparison(rows, baseline, treatment):
    pairs = []
    for metric in (0, 1):
        d = [r[treatment][metric] - r[baseline][metric] for r in rows]
        pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d)
        pairs.append([pos, neg, d.count(0), sum(d)])
    w, l = pairs[1][:2]
    p = min(1, 2 * sum(comb(w + l, k) for k in range(min(w, l) + 1)) / (2 ** (w + l)))
    return dict(positions=pairs[0], whole=pairs[1], exact_p=p)


def role_scores(base, model, filename):
    data = load(filename)
    assert data['arms'] == ARMS and len(data['profiles']) == 10
    rows = []
    for ref, row in zip(base, data['profiles'], strict=True):
        assert row['positions'] == ref['positions']
        cells = row['scores']
        assert len(cells) == 3 and cells[2] == ref['joint_figure14'][model]
        for micro, macro in cells:
            assert type(micro) is int and 0 <= micro <= row['positions']
            assert type(macro) is int and macro == int(micro == row['positions'])
        rows.append(cells)
    if model == GLM:
        # The unprojected answer for anonymous profile 4 required a larger output cap.
        matched = [r for k, r in enumerate(rows, 1) if k != 4]
        print('GLM 16,384-token complete triples', len(matched),
              [totals(group) for group in zip(*matched, strict=True)])
    return dict(hits=[totals(group) for group in zip(*rows, strict=True)],
                records_minus_original=comparison(rows, 0, 1),
                joint_minus_records=comparison(rows, 1, 2),
                joint_minus_original=comparison(rows, 0, 2))


def binary_and_suitability(base):
    extra = load('binary_glm.json')
    missing = {(k+1, ARMS[j]) for k, row in enumerate(base)
               for j, value in enumerate(row['exact'][GLM]) if value is None}
    assert len(missing) == len(extra) == 2
    assert {(v['profile'], v['arm']) for v in extra} == missing
    report = {}
    for grader in (GLM, DEEPSEEK):
        original = [r['exact'][grader] for r in base]
        complete = [row for row in original if None not in row]
        rows = [row[:] for row in original]
        if grader == GLM:
            for v in extra:
                k, j = v['profile'] - 1, ARMS.index(v['arm'])
                assert v['original'] is None and rows[k][j] is None
                assert v['positions'] == base[k]['positions'] and v['supplement_exact'] in (0, 1)
                rows[k][j] = v['supplement_exact']
        report[grader] = dict(complete_n=len(complete), complete_exact=totals(complete),
                              supplemented_exact=totals(rows), suitable=totals([r['suitable'][grader] for r in base]))
    return report


def records():
    ledger = load('../../records47_v1/grades.json')
    addition = load('records_glm.json')
    assert len(ledger) == 47 and sum(r[1] for r in ledger) == 283
    assert sum(x is None for r in ledger for g in r[3] for x in g) == 1
    bad, = [r for r in ledger if r[3][1][2] is None]
    assert addition['first'] is None and addition['positions'] == bad[1] == 8
    assert addition['supplement'] == [8, 1]
    print('Original GLM complete triples', len(ledger) - 1,
          [totals([r[3][1][i] for r in ledger if r is not bad]) for i in (1, 2, 0)])
    bad[3][1][2] = addition['supplement']
    for j, name in enumerate((QWEN, GLM)):
        for group in (ledger, [r for r in ledger if not r[2]]):
            rows = [[r[3][j][i] for i in (1, 2, 0)] for r in group]
            print(name, 'Prior Drive, Records, Compiled', len(rows),
                  [totals(col) for col in zip(*rows, strict=True)], comparison(rows, 1, 2))


def severity():
    table = load('severity.json')
    assert table['arms'] == ARMS and table['fields'] == ['Judge', 'FB', 'UPB', 'RII', 'LF', 'VG']
    changed = {tuple(x) for x in table['clarified']}
    assert len(changed) == len(table['clarified'])
    assert all(m in (QWEN, GLM) and 1 <= k <= 10 and a in ARMS for m, k, a in changed)
    for model in (QWEN, GLM):
        rows = table['scores'][model]
        assert len(rows) == 10 and all(len(row) == 3 for row in rows)
        assert all(len(v) == 6 and all(type(x) is int and 0 <= x <= 5 for x in v)
                   for row in rows for v in row)
        print(model, 'Judge clarifications by arm', Counter(a for m, k, a in changed if m == model),
              'severity totals', [totals(col) for col in zip(*rows, strict=True)])


def main():
    if not __debug__:
        raise ValueError('Run without -O')
    frozen = load('../projection10.json')
    base = frozen['profiles']
    assert frozen['arms'] == ARMS and len(base) == 10 and sum(v['positions'] for v in base) == 66
    assert totals([v['removed'] for v in base]) == [18, 6, 1]
    assert totals([v['references'] for v in base]) == [8, 18, 6]
    print('Contrasts give profiles with gains, losses, ties, then net hits.')
    print(QWEN, role_scores(base, QWEN, 'projection.json'))
    print(GLM, role_scores(base, GLM, 'projection_glm.json'))
    print(binary_and_suitability(base))
    records()
    severity()


if __name__ == '__main__':
    main()
