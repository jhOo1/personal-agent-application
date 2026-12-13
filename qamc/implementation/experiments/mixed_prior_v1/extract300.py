"""Build anonymous error-count margins from the 300 completed multi-profile cases.

Run python -B extract300.py path/to/rp.zip [--write]. No service calls.
"""
import argparse
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(BASE / 'experiments'))
from bench_completion import rpe
from qamc.common import sha
from paired300 import check, verify_release

FOLDER = BASE.parent / 'manuscript/revisions/v4.12'


def errors(score, n):
    if not score or score.get('Micro') is None:
        return None
    assert score['Macro'] == int(score['Micro'] == n)
    return n - score['Micro']


def pair(row):
    return [errors(row['scores'][j], row['positions']) for j in (0, 2)]


def extract(archive):
    # Indexed panel carries this run's five Qwen scores, in a separate order.
    # _coverage checks the entire score-vector multiset, not just one method.
    rows, _, indexed = rpe._coverage()
    tracks = sorted({r['track'] for r in rows if r['track'].endswith('/multi')})
    with ZipFile(archive) as z:
        data = {}
        for t, digest in zip(tracks, [rpe.EXPLICIT_SOURCE, rpe.SOURCE]):
            raw = z.read(f'RPEval-{rpe.REVISION}/benchmark_dataset/{t}_testset.json')
            assert sha(raw) == digest
            data[t] = json.loads(raw)
    questions = {r['question'] for items in data.values() for r in items}
    tags = {q: j for j, q in enumerate(sorted(questions, key=sha))}
    rerun = json.loads((FOLDER / 'des2gen_split.json').read_bytes())['rerun']
    blocks = []
    for t, items in data.items():
        for n in sorted({len(r['intent_type']) for r in items}):
            free = [r for r in rows if r['track'] == t and r['positions'] == n]
            members = []
            for i, item in enumerate(items):
                roles = item['intent_type']
                if len(roles) != n:
                    continue
                assert 'A' in roles and set(roles) <= set('ABC')
                a = d = None
                ref = indexed.get((t, i))
                if ref is not None:
                    free.remove(ref)
                    a, d = pair(ref)
                    assert a is not None
                if t in rerun:
                    j, size, hits, macro = rerun[t][i]
                    assert i == j and n == size and macro == int(n == hits)
                    d = n - hits
                mixed = int(set(roles) != {'A'})
                members.append([tags[item['question']], i, mixed, a, d])
            unused = sorted([[a, None if t in rerun else d] for a, d in map(pair, free)])
            blocks.append(dict(split=t[:3], n=n, rows=members, remaining=unused))
    return blocks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = extract(args.archive)
    result = check(FOLDER, data)
    output = HERE / 'refresh300.json'
    if args.write:
        output.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf8')
    assert data == json.loads(output.read_bytes())
    if not args.write and (FOLDER / output.name).is_file():
        assert data == json.loads((FOLDER / output.name).read_bytes())
        verify_release(FOLDER, args.archive)
    print(result)
