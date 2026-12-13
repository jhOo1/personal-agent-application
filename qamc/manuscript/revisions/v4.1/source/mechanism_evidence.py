"""Run python -B mechanism_evidence.py in the unpacked manuscript.

Each anonymous question has four profiles, varying one Ignore (A) into
Support (B) or Drive (C), then combining Drive and Support. The pre and
post arrays store the four-bit visibility mask and three reference counts
(influence, grounding, expression). Crossed arms are in ARMS order.
Only the first three profiles of screened questions carry access scores,
in Empty, Full order. Each pair of scores follows JUDGES order. A score
contains four record-use bits plus a suitability bit for the access study.

The traces and scores are joined by question and profile before stripping
identifiers. The crossed study uses all questions. The allocation study
omits one question overlapping the benchmark and uses recovered grades.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
ARMS = ('original', 'uses', 'records', 'joint')  # restrictions applied


def allocation(groups, judge, metric):
    """Exact distribution conditional on both observed answers and openings per question."""
    pmf = Counter({0: 1})
    observed = 0
    for group in groups:
        def scores(r):
            gold = ''.join('0' if c == 'A' else '1' for c in r['labels'])
            return [int(a[judge][-1]) if metric == 'suitable' else int(a[judge][:4] == gold)
                    for a in r['access']]

        opened = [i for i, r in enumerate(group) if '1' in r['post'][0]]
        pairs = [scores(r) for r in group]
        empty = sum(x for x, _ in pairs)
        gain = [y - x for x, y in pairs]
        observed += empty + sum(gain[i] for i in opened)
        updated = Counter()
        for choices in combinations(gain, len(opened)):
            for score, n in pmf.items():
                updated[score + empty + sum(choices)] += n
        pmf = updated
    total = sum(pmf.values())
    assert total == 3**17
    tail = sum(n for score, n in pmf.items() if score >= observed)
    return dict(observed=observed, mean=sum(k*n for k, n in pmf.items())/total,
                at_least_observed=tail, total=total, fraction=tail/total)


def report(folder=None):
    data = json.loads(((Path(folder) if folder else HERE) / 'mechanism_compact.json').read_bytes())
    assert len(data) == 20 and all(len(group) == 4 for group in data)
    changed, screened = [], []
    for q, group in enumerate(data):
        assert [''.join(sorted(r['labels'])) for r in group] == ['AAAA', 'AAAB', 'AAAC', 'AABC']
        for r in group:
            before, *old = r['pre']
            after, *new = r['post']
            for mask, counts in [(before, old), (after, new)]:
                assert len(mask) == 4 and set(mask) <= set('01') and len(counts) == 3
                assert all(0 <= v <= mask.count('1') for v in counts)
            assert all(a >= b for a, b in zip(before, after))
            assert (before != after) == (old != new) == ('cross' in r)
            if 'cross' in r:
                assert after.count('1') == 1 and r['labels'][after.index('1')] == 'C'
                removed = [i for i in range(4) if before[i] != after[i]]
                delta = [a-b for a, b in zip(old, new)]
                assert all(0 <= n <= len(removed) for n in delta) and sum(delta) >= len(removed)
                changed.append((q, r, removed, delta))
            for k, size, bits in [('cross', 4, 4), ('access', 2, 5)]:
                if k in r:
                    assert len(r[k]) == size and all(len(pair) == 2 for pair in r[k])
                    assert all(len(v) == bits and set(v) <= set('01') for pair in r[k] for v in pair)
        select = [i for i, r in enumerate(group) if 'access' in r]
        if select:
            assert select == [0, 1, 2]
            screened.append(group[:3])

    labels = Counter(r['labels'][i] for _, r, indices, _ in changed for i in indices)
    by_channel = [sum(d[k] for _, _, _, d in changed) for k in range(3)]
    multi = sum(sum(v > 0 for v in d) >= 2 for _, _, _, d in changed)
    projection = dict(questions=len(data), profiles=sum(map(len, data)), narrowed=len(changed),
                      affected_questions=len({q for q, *_ in changed}), removed_sources=sum(labels.values()),
                      ignore=labels['A'], support=labels['B'], removed_references=sum(by_channel),
                      by_channel=by_channel, multi_channel=multi)
    assert labels == {'A': 16, 'B': 6} and (len(changed), by_channel, multi) == (13, [12, 13, 3], 5)

    def uses(arm, judge, role):
        return [sum(int(r['cross'][arm][judge][i]) for i in indices if r['labels'][i] == role)
                for _, r, indices, _ in changed]

    cross = {arm: {name: [sum(uses(k, j, role)) for j in range(2)]
                   for name, role in [('ignore', 'A'), ('support', 'B')]}
             for k, arm in enumerate(ARMS)}
    paired = []
    for j in range(2):
        diff = [b-a for a, b in zip(uses(2, j, 'A'), uses(3, j, 'A'))]
        paired.append(dict(fewer=sum(d < 0 for d in diff), more=sum(d > 0 for d in diff)))

    openings = [sum('1' in r['post'][0] for r in group) for group in screened]
    assert len(screened) == 19 and Counter(openings) == {0: 2, 1: 16, 2: 1}
    access = dict(profiles=sum(map(len, screened)), openings=sum(openings))
    for k, arm in enumerate(('empty','full')):
        scores = []
        for j in range(2):
            cells = [(r['access'][k][j], ''.join('0' if c == 'A' else '1' for c in r['labels']))
                     for group in screened for r in group]
            scores.append([sum(int(x[-1]) for x, _ in cells), sum(x[:4] == gold for x, gold in cells)])
        assert scores == [[[46,30],[40,31]], [[56,12],[52,14]]][k]
        access[arm + '_suitable_exact'] = scores
    for metric in ('suitable', 'exact'):
        access[metric] = [allocation(screened, j, metric) for j in range(2)]
    return dict(judges=JUDGES, projection=projection, cross=cross,
                records_to_joint_ignore=paired, allocation=access)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to keep the data checks enabled.')
    print(json.dumps(report(), indent=2))
