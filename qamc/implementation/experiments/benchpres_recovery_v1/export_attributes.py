"""Export the released labels, five binary judgments and task ratings. No model calls."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

SOURCE = 'ed6229ab15974f96b3bf8e1fdfcc7e19dc067f889d18babb6abe9fec0a55c300'
METHODS = ('SELECTIVITY', 'DES2GEN', 'QAMC')


def bits(values):
    assert len(values) == 5 and all(type(x) is bool for x in values)
    return ''.join(str(int(x)) for x in values)


def export(folder):
    sys.path.insert(0, str(folder / 'libs'))
    import duckdb
    release = folder / 'benchpres.parquet'
    assert sha256(release.read_bytes()).hexdigest() == SOURCE
    with duckdb.connect(':memory:') as db:
        rows = db.execute(
            'SELECT prompt, preference_label, task, name '
            'FROM read_parquet(?, file_row_number=true) ORDER BY file_row_number',
            [str(release)]).fetchall()
    assert len(rows) == len(set((row[2], row[3]) for row in rows)) == 390
    assert len({row[2] for row in rows}) == 39 and len({row[3] for row in rows}) == 10
    uid = [sha256(json.dumps(r[0], ensure_ascii=False).encode()).hexdigest() for r in rows]
    labels = [bits(row[1]) for row in rows]

    def encode(record, index):
        fields = record['fields']
        attrs = [fields[f'BenchAttr{k}'] for k in range(5)]
        assert bits([a['applicable'] for a in attrs]) == labels[index]
        rating = fields['BenchComplete']['completeness']
        assert type(rating) is int and 1 <= rating <= 5
        return bits([a['follow'] for a in attrs]) + str(rating)

    assigned, hashes, routes = {}, {}, {}
    for layer in [folder / 'receipts', *sorted(folder.glob('selector-recovery-*'))]:
        for path in sorted((layer / 'scores').glob('*.json')):
            record = json.loads(path.read_bytes())
            i, method, draw = record['index'], record['method'], record['draw']
            assert path.stem == f'{i:03d}-{method}-{draw}' and record['uid'] == uid[i]
            assert method in METHODS and draw in (1, 2, 3) and path.stem not in assigned
            assigned[path.stem] = encode(record, i)
            hashes[path.stem] = record['answer_sha256']
            assert routes.setdefault(i, record['route']) == record['route']
    assert len(assigned) == 3510 and Counter(routes.values()) == {'compiled': 156, 'gate': 234}

    # An unchanged draft has exactly the delivery text and keeps all six grades.
    alternates = {}
    for group, name, count, link in [('pre-render-40', 'QAMC', 40, 'delivered_sha256'),
                                      ('full-exposure-render', 'SELECTIVITY', 77, 'actor_sha256')]:
        paths = sorted((folder / group / 'scores').glob('*.json'))
        assert len(paths) == count
        for path in paths:
            record = json.loads(path.read_bytes())
            i, method, draw = path.stem.split('-')
            assert record['id'] == path.stem and method == name and routes[int(i)] == 'compiled'
            assert hashes[path.stem] == record[link]
            assert record['actor_sha256'] != record['delivered_sha256']
            alternates[path.stem] = encode(record, int(i))

    output = []
    for i, gold in enumerate(labels):
        row = [gold, int(routes[i] == 'compiled')]
        for d in range(1, 4):
            keys = [f'{i:03d}-{method}-{d}' for method in METHODS]
            row.append(' '.join([assigned[k] for k in keys] +
                                [alternates.get(k, '-') for k in (keys[0], keys[2])]))
        output.append(row)
    return output


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Usage: python -B export_attributes.py RUN_DIRECTORY')
    records = export(Path(sys.argv[1]).resolve())
    print('[\n' + ',\n'.join(json.dumps(x) for x in records) + '\n]')
