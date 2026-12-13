"""Check Des2Gen receipts offline. Export only ordered, anonymous outcome counts."""
import argparse
import json
from pathlib import Path

from des2gen import SPLITS, fill, rpe, run_group


def export(root, output, target):
    repeated = {}
    for group, split in SPLITS.items():
        folder = output / ('des2gen_' + group)
        assert {p.stem for p in folder.glob('*.json')} == {f'{i:03}' for i in range(150)}
        run_group(root, output, group, False)
        grades = []
        for i in range(150):
            item = json.loads((folder / f'{i:03}.json').read_bytes())
            assert item['method'] == folder.name and item['index'] == i
            assert item['status'] == 'graded' and item['model'] == fill.ACTIVE
            stages = [s[0] for s in item['trace']]
            judge = 'DetailedJudge' if split == rpe.SINGLE else 'Figure14Judge'
            # A truncated generation may be retried with the larger ceiling.
            # The offline replay checks both wire hashes and the failure reason.
            assert stages[0] == 'Selector' and stages.count('Actor') in (1, 2)
            assert stages.index('Actor') < stages.index(judge)
            n = item['positions']
            hits = item['scores']['Micro']
            full = item['scores']['Macro']
            assert type(hits) is int and 0 <= hits <= n and full == int(hits == n)
            grades.append([i, n, hits, full])
        repeated[split] = grades
    source = json.loads((rpe.BASE / rpe.FIVE / 'ANONYMOUS.json').read_bytes())
    ix = source['arms'].index('DES2GEN')
    retained = {}
    for split in sorted({r['track'] for r in source['rows']} - set(repeated)):
        items = [r for r in source['rows'] if r['track'] == split]
        assert len(items) == 150
        retained[split] = dict(requests=len(items), positions=sum(x['positions'] for x in items),
                               Micro=sum(x['scores'][ix]['Micro'] for x in items),
                               Macro=sum(x['scores'][ix]['Macro'] for x in items))
    record = dict(model=fill.ACTIVE, method='Des2Gen', revision=rpe.REVISION,
                  retained=retained, columns=['index','positions','Micro','Macro'],
                  rerun=repeated)
    counts = dict(retained)
    for split, rows in repeated.items():
        counts[split] = dict(requests=len(rows), positions=sum(x[1] for x in rows),
                             Micro=sum(x[2] for x in rows), Macro=sum(x[3] for x in rows))
    assert len(counts) == 4 and sum(x['positions'] for x in counts.values()) == 1906
    assert sum(x['requests'] for x in counts.values()) == 600
    print(counts)
    for k, denom in [('Micro',1906), ('Macro',600)]:
        n = sum(x[k] for x in counts.values())
        print(f'{k}: {n}/{denom} ({100*n/denom:.2f}%)')
    target.write_text(json.dumps(record, separators=(',',':')) + '\n', encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('root', 'output', 'target'):
        parser.add_argument(key, type=Path)
    export(**vars(parser.parse_args()))
