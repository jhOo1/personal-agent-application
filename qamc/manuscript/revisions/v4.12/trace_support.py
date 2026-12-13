"""Trace what changes when C gains a Support record at the expense of an Ignore.

Use cached inputs, answers and two graders. Never infer a source from a score.
"""
from collections import Counter
import json
from pathlib import Path

from prior_counts import JUDGES, KEYS, NAMES, read

HERE = Path(__file__).resolve().parent
PATHS = ('visible', 'selection', 'same_sources', 'unchanged')


def trace(folder=HERE, exclude=()):
    traces = {(z['id'], z['role']): z for z in
              json.loads((folder / 'projection_trace.json').read_bytes())}
    data = read(folder)
    results = {k: Counter() for k in KEYS}
    for c, d in zip(data[2::4], data[3::4]):
        i = c['id']
        if i in exclude:
            continue
        assert i == d['id'] and c['role'] == 'C' and d['role'] == 'D'
        pos = d['labels'].index('B')
        assert d['labels'].replace('B', 'A') == c['labels']
        evidence = set()
        for k in KEYS:
            a, b = c['arms'][k], d['arms'][k]
            visible = 'M' + str(pos) in b['visible']
            changed = a['packet'] != b['packet']
            assert bool(a['packet']) and bool(b['packet'])
            assert changed == (a['sha'] != b['sha'])
            if visible:
                assert changed
                group = 'visible'
            elif not changed:
                assert a['visible'] == b['visible']
                group = 'unchanged'
            elif a['visible'] != b['visible']:
                group = 'selection'
            else:
                # Identical source list excluding the substituted position.
                assert k == 'compiled' and 'M' + str(pos) not in a['visible']
                for role, arm in [('C', a), ('D', b)]:
                    t = traces[i, role]
                    assert arm['packet'] == t['post_hash'] and arm['visible'] == t['post_ids']
                group = 'same_sources'
            votes = [b[j]['use'][pos] for j in JUDGES]
            assert len(votes) == 2 and set(votes) <= {'0', '1'}
            if votes == ['1', '1']:
                evidence.add((k, group))
            tally = results[k]
            tally[group] += 1
            tally[group, 'joint'] += int(votes == ['1', '1'])
            tally['changed'] += int(changed)
            tally['credited'] += int(votes == ['1', '1'])
            tally['disagree'] += int(votes[0] != votes[1])
        if {('prior', 'unchanged'), ('compiled', 'visible')} <= evidence:
            results['compiled']['same_question'] += 1
    return results


def rows(summary):
    for k, name in zip(KEYS, NAMES):
        counts = summary[k]
        cells = [str(counts['changed']), str(counts['credited'])]
        for path in PATHS:
            n = counts[path]
            cells.append(str(counts[path, 'joint']) + '/' + str(n) if n else r'\NA')
        prefix = r'\rowcolor{ours}' if k == 'compiled' else ''
        yield prefix + ' & '.join([name] + cells) + r'\\'


def check(folder=HERE):
    summary = trace(folder)
    assert [summary[k]['changed'] for k in KEYS] == [0, 20, 19, 3, 18]
    assert [summary[k]['credited'] for k in KEYS] == [7, 17, 16, 10, 11]
    for k in KEYS:
        assert sum(summary[k][p] for p in PATHS) == 20
    assert summary['compiled']['visible', 'joint'] == 8
    assert summary['prior']['unchanged', 'joint'] == 8
    sensitivity = trace(folder, exclude=[147])
    assert sensitivity['compiled']['visible', 'joint'] == 8
    assert sensitivity['prior']['unchanged', 'joint'] == 8
    assert summary['compiled']['same_question'] == sensitivity['compiled']['same_question'] == 5
    return list(rows(summary))


if __name__ == '__main__':
    print('\n'.join(check()))
