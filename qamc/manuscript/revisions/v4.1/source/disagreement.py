"""Exact sensitivity of shared and separate gains to disputed suitability ratings.

Run beside joint_choice.py and joint_choice.json. Only the Python standard
library is needed. Optional local source checks use the original RPEval ZIP.
"""
import argparse
from collections import Counter
from fractions import Fraction
from io import BytesIO
from itertools import product
import json
from pathlib import Path
from zipfile import ZipFile

import joint_choice as jc


HERE = Path(__file__).resolve().parent
# Positions are zero-based in this exact anonymous file, never benchmark indices.
FINGERPRINT = '3ef3bbc007a4a2f69fca7a7aa3eda7f57a93838ea07796f309a9e1fe29255623'
OTHER_ALTERNATES = {20, 22, 32, 34, 39}
MULTI = ('RPEval-0f8bce80a03e6b86426485264b14ae7de49cc8f9/'
         'benchmark_dataset/explicit_preference/multi_testset.json')


def check_subset(sources, archive):
    """Rebuild the exact Ignore-set restriction using the ordering in jc.extract."""
    with ZipFile(archive) as z:
        if 'rp.zip' in z.namelist():
            with ZipFile(BytesIO(z.read('rp.zip'))) as inner:
                raw = json.loads(inner.read(MULTI))
        else:
            raw = json.loads(z.read(MULTI))
    records = json.loads((Path(sources) / 'outcomes.json').read_bytes())
    records.sort(key=lambda r: jc.digest([r['arms'][a]['sha256'] for a in jc.ARMS]))
    exceptions = set()
    for i, record in enumerate(records):
        orig, alt = raw[record['row']], raw[record['alt']]
        assert orig['question'] == alt['question'] and set(alt['intent_type']) == {'A'}
        roles = orig['intent_type']
        assert roles == record['roles'] and len(roles) == len(orig['persona'])
        ignore = {x for x, label in zip(orig['persona'], roles) if label == 'A'}
        if ignore != set(alt['persona']):
            exceptions.add(i)
    assert exceptions == OTHER_ALTERNATES


def outcomes(row, aliases, pool):
    """Resolve each disputed (distinct draft, profile) once within a question."""
    keys = tuple(dict.fromkeys(aliases[jc.CODES.index(k)] for k in pool))
    cells = [sorted(set(votes)) for k in keys for votes in zip(*row[k][:2])]
    disputed = sum(len(values) == 2 for values in cells)
    local = Counter()
    for bits in product(*cells):
        pairs = dict(zip(keys, zip(bits[::2], bits[1::2])))
        baseline = sum(pairs['E'])
        shared = max(map(sum, pairs.values()))
        separate = sum(map(max, zip(*pairs.values())))
        local[shared - baseline, separate - shared] += 1
    assert local.total() == 2**disputed
    # Keeping either grader everywhere, or rejecting every disputed cell,
    # must give a feasible pair even if several arms share one answer.
    assert all(jc.bsp(row, pool, j)[3:] in local for j in range(3))
    return local, len(cells), disputed


def summarize(sample, pool):
    """Keep the joint support of (S-B, P-S) and exact counts of resolutions."""
    totals = Counter({(0, 0): 1})
    cells = disputes = 0
    for row, aliases in sample:
        local, n, d = outcomes(row, aliases, pool)
        cells += n
        disputes += d
        combined = Counter()
        for (a, b), count in totals.items():
            for (x, y), ways in local.items():
                combined[a+x, b+y] += count * ways
        totals = combined
    assert totals.total() == 2**disputes
    assert all(x >= 0 and y >= 0 and x+y > 0 for x, y in totals)
    shared, separate = zip(*totals)
    ratios = [(Fraction(x, x+y), x, y) for x, y in totals]
    low, high = min(ratios), max(ratios)
    # Feasibility of the two corners is specific to these four panels.
    assert low[1:] == (min(shared), max(separate))
    assert high[1:] == (max(shared), min(separate))
    return dict(questions=len(sample), pool=pool, unique_cells=cells, disputed=disputes,
                resolutions=totals.total(), distinct_totals=len(totals),
                shared_gain=[min(shared), max(shared)],
                separate_gain=[min(separate), max(separate)],
                shared_fraction=[str(low[0]), str(high[0])],
                worst_pair=low[1:], resolutions_at_worst_pair=totals[low[1:]])


def report(folder=HERE, sources=None, archive=None):
    data = json.loads((Path(folder) / 'joint_choice.json').read_bytes())
    assert jc.digest(data) == FINGERPRINT, 'The subset requires the frozen row order'
    if sources is not None:
        assert jc.extract(sources) == data, 'Question bindings, grades or text identities differ'
    if archive is not None:
        if sources is None:
            raise ValueError('The archive check also needs the paired advice source directory')
        check_subset(sources, archive)
    sample = [(row, raw[0]) for row, raw in zip(jc.decode(data), data['rows'], strict=True)]
    subset = [item for i, item in enumerate(sample) if i not in OTHER_ALTERNATES]
    assert (len(sample), len(subset)) == (47, 42)
    results = [summarize(rows, pool) for rows in (sample, subset) for pool in ('EQ', 'EQBF')]
    assert [(r['disputed'], r['shared_gain'], r['separate_gain']) for r in results] == [
        (19, [10, 18], [2, 7]), (46, [21, 36], [1, 6]),
        (17, [8, 16], [2, 7]), (39, [17, 30], [1, 6])]
    return results


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions to verify the frozen data.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, help='optional paired_advice_v1 directory')
    parser.add_argument('--archive', type=Path, help='optional RPEval ZIP, requires --sources')
    args = parser.parse_args()
    if args.archive and not args.sources:
        parser.error('--archive also requires --sources')
    print(json.dumps(report(sources=args.sources, archive=args.archive), indent=2))
