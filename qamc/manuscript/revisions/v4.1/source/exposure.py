"""Separate a change in what the reader passes from a change in what the writer needs."""
from collections import Counter, defaultdict
import json
from score import TIED, UNIQUE, grid, unique_minimum, report

PURE = ('prior', 'broad', 'before', 'stripped')


def audit(path, builder):
    source = json.loads(path.read_bytes())['rows']
    data = builder()
    by_input = defaultdict(set)
    for ((task, records), _), r in zip(data, source):
        assert r['public'] == grid.digest((task, records))
        for k in PURE:
            a = r['arms'][k]
            if a['request'] is None:
                continue
            given = [rec for rec in records if rec['memory_id'] in a['visible']]
            assert grid.digest((given, {})) == a['packet']
            by_input[(r['plan'], grid.digest(task), a['packet'])].add(
                (a['request'], a['answer'], a['choice']))
    assert all(len(c) == 1 for c in by_input.values())
    observations = []
    missing = defaultdict(list)
    for i, (((task, records), g), r) in enumerate(zip(data, source)):
        result = []
        for mode, wanted in enumerate(({'required'}, {'required', 'secondary'})):
            view = [rec for rec, role in zip(records, g['roles']) if role in wanted]
            key = r['plan'], grid.digest(task), grid.digest((view, {}))
            if key not in by_input:
                missing[key].append((i, mode))
                result.append(None)
            else:
                choice = next(iter(by_input[key]))[-1]
                result.append(int(g['winner'] == choice))
        observations.append(result)
    return observations, list(missing.values())


def check():
    report()
    tied, a = audit(TIED, grid.verify)
    unique, b = audit(UNIQUE, unique_minimum)
    assert len(a) == 3 and all(len(x) == 2 for x in a)
    assert len(b) == len(b[0]) == 1
    assert all(i % 2 == 0 and (i+1, 0) in m for m in a for i, _ in m[:1])
    whole = [i for i in range(16) if all(None not in v[j] for j in [2*i, 2*i+1]
                                        for v in (unique, tied))]
    matched = [[sum(z[i][k] for m in whole for i in (2*m, 2*m+1))
                for k in (0, 1)] for z in (unique, tied)]
    # Missing tied controls are one shared response for two opposing keys.
    assert all(x == 1 for x, _ in unique) and all(y == 1 for _, y in tied)
    assert sum(x or 0 for x, _ in tied) == 13
    assert sum(y or 0 for _, y in unique) == 31
    return dict(complete_menus=whole, complete_totals=matched, missing_tied=a, missing_unique=b,
                unique_change=[-1, 0], tied_change=[16, 19])


if __name__ == '__main__':
    print(json.dumps(check()))
