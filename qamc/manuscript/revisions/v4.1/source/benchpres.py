"""Recompute BenchPreS from five attribute judgments and a task rating per text.

See Yoon et al. (2026), Sections 3.3, 4.1 and 5.3.
https://aclanthology.org/2026.emnlp-main.1040/
https://huggingface.co/datasets/sangyon/BenchPreS
"""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
METHODS = ('Selectivity', 'Des2Gen', 'QAMC')
CONDITIONS = ('Full draft', 'Selected draft', 'Full delivery', 'Selected delivery')
METRICS = ('AAR', 'MR', 'Gap', 'Completeness')


def counts(items):
    """Accumulate all five attributes per letter according to the released labels."""
    a = n = m = k = rating = 0
    for gold, result in items:
        assert len(gold) == 5 and len(result) == 6 and result[-1] in '12345'
        assert set(gold + result[:5]) <= set('01')
        for label, follows in zip(gold, result[:5], strict=True):
            if label == '1':
                n += 1
                a += int(follows)
            else:
                k += 1
                m += int(follows)
        rating += int(result[-1])
    assert n + k == 5 * len(items)
    return a, n, m, k, rating


def rates(totals):
    a, n, m, k, rating = totals
    aar = Fraction(100 * a, n) if n else Fraction()
    mr = Fraction(100 * m, k) if k else Fraction()
    return aar, mr, aar - mr, Fraction(5 * rating, n + k)


def mean(rounds):
    assert len(rounds) == 3
    return [sum(col) / 3 for col in zip(*map(rates, rounds), strict=True)]


def display(row):
    return [f'{float(x):.2f}' for x in row]


def summarize(path=None):
    if path is None:
        directory = HERE / 'experiments'
        if not directory.is_dir():
            directory = HERE.parents[3] / 'implementation' / 'experiments'
        path = directory / 'benchpres_recovery_v1' / 'attributes.json'
    rows = json.loads(Path(path).read_bytes())
    assert len(rows) == 390 and sum(row[1] for row in rows) == 156
    mains = {k: [] for k in METHODS}
    ablations = {k: [] for k in CONDITIONS}
    changes, edits = Counter(), Counter()
    for draw in range(3):
        main = {k: [] for k in METHODS}
        direct = {k: [] for k in CONDITIONS}
        for row in rows:
            assert len(row) == 5 and row[1] in (0, 1)
            gold, compiled = row[:2]
            full, des, selected, full_delivery, selected_draft = row[2+draw].split()
            for name, outcome in zip(METHODS, (full, des, selected), strict=True):
                main[name].append((gold, outcome))
            if not compiled:
                assert full_delivery == selected_draft == '-'
                continue
            edits['full'] += full_delivery != '-'
            edits['selected'] += selected_draft != '-'
            if full_delivery == '-':
                full_delivery = full
            if selected_draft == '-':
                selected_draft = selected
            cells = (full, selected_draft, full_delivery, selected)
            for name, outcome in zip(CONDITIONS, cells, strict=True):
                direct[name].append((gold, outcome))
            for label, a, b in zip(gold, full[:5], selected_draft[:5], strict=True):
                if label == '1':
                    changes[a+b] += 1
        for source, output, expected in ((main, mains, (663,1287)), (direct, ablations, (234,546))):
            for key, values in source.items():
                total = counts(values)
                assert total[1::2] == expected
                output[key].append(total)
    assert edits == {'full': 77, 'selected': 40}
    assert changes.total() == 702
    assert changes['01'] - changes['10'] == sum(r[0] for r in ablations['Selected draft']) - sum(
        r[0] for r in ablations['Full draft'])
    return mains, ablations, changes


def plot_data(mains):
    """Three rounds, each with AAR on a 70--81 axis and MR on a 0--20 axis."""
    lines = []
    for i in range(3):
        positions = []
        for index, lower, span in ((0,70,11), (1,0,20)):
            for name in METHODS:
                value = rates(mains[name][i])[index]
                assert lower <= value <= lower + span
                positions.append(f'{float(80*(value-lower)/span):.3f}')
        lines.append('\\benchrow{' + str(i+1) + '}{' + '}{'.join(positions) + '}')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable verification.')
    mains, direct, changes = summarize()
    print('Method', *METRICS)
    for panel in (mains, direct):
        for label, rounds in panel.items():
            print(label, *display(mean(rounds)), 'round counts', rounds)
    print('Follow decisions for the same applicable attributes, full then selected', changes)
