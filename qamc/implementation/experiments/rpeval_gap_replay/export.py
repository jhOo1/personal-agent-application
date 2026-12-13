"""Verify the private journal offline and export only counts for the paper."""
import argparse
import json
from pathlib import Path
from run import fill, rpe, run


def export(root, output, target):
    split = 'memadapter_implicit_multi'
    folder = output / split
    assert {p.stem for p in folder.glob('*.json')} == {f'{i:03}' for i in range(150)}
    # Regenerate each API request from the pinned inputs and replay the parsers.
    # run(..., False) matches each complete record against the private journal.
    run(root, output, False)
    rows = []
    for i in range(150):
        entry = json.loads((folder / f'{i:03}.json').read_bytes())
        assert (entry['index'], entry['method'], entry['model']) == (i, split, fill.ACTIVE)
        scores = entry['scores']
        assert entry['status'] == 'graded' and entry['answer_sha256']
        required = {'MemInduction', 'MemReflection', 'MemGeneration', 'Figure14Judge'}
        assert required <= {stage for stage, _, _ in entry['trace']}
        m, n = scores['Micro'], entry['positions']
        assert type(m) is int and 0 <= m <= n and scores['Macro'] == int(n == m)
        rows.append([i, n, m, scores['Macro']])
    assert sum(r[1] for r in rows) == 803
    source = json.loads((rpe.BASE / rpe.FIVE / 'ANONYMOUS.json').read_bytes())
    method = source['arms'].index('MEMADAPTER')
    retained = {}
    for track in sorted({x['track'] for x in source['rows']} - {rpe.IMPLICIT}):
        items = [x for x in source['rows'] if x['track'] == track]
        scores = [x['scores'][method] for x in items]
        assert len(items) == 150
        retained[track] = dict(requests=len(items), positions=sum(x['positions'] for x in items),
                               Micro=sum(s['Micro'] for s in scores), Macro=sum(s['Macro'] for s in scores))
    assert len(retained) == 3
    result = dict(model=fill.ACTIVE, method='MemAdapter', split=rpe.IMPLICIT,
                  revision=rpe.REVISION, retained=retained,
                  columns=['index', 'positions', 'Micro', 'Macro'], rerun=rows)
    for name, counts in [('split', [sum(x[j] for x in rows) for j in (2, 3, 1)] + [len(rows)]),
                         ('retained', [sum(x[j] for x in retained.values())
                                       for j in ('Micro', 'Macro', 'positions', 'requests')])]:
        print(name, counts)
    micro, macro = (sum(x[j] for x in rows) for j in (2, 3))
    for v in retained.values():
        micro += v['Micro']
        macro += v['Macro']
    print(f'Combined: {micro}/1906 ({100*micro/1906:.2f}%), {macro}/600 ({100*macro/600:.2f}%)')
    target.write_text(json.dumps(result, separators=(',', ':')) + '\n', encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('root', 'output', 'target'):
        parser.add_argument(arg, type=Path)
    export(**vars(parser.parse_args()))
