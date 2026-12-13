"""Offline reproduction of the predeclared paired test and secondary outcomes."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

if __name__ == '__main__':
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from benefit import summarize, ARMS

HERE = Path(__file__).resolve().parent


def distinct_scores(panel):
    """Each distinct text is scored once per person and judge within a question."""
    matrix = Counter()
    for row in panel:
        ids = {i for arm in row['slots'].values() for i in arm if i is not None}
        assert ids == set(range(len(row['scores'])))
        for first, second in row['scores']:
            matrix.update(zip(first, second, strict=True))
    complete = sum(v for pair,v in matrix.items() if None not in pair)
    return dict(texts=sum(len(r['scores']) for r in panel),
                paired_ratings=complete, agree=sum(matrix[g,g] for g in range(3)),
                opposite_ends=matrix[0,2] + matrix[2,0],
                by_grade=[[matrix[i,j] for j in range(3)] for i in range(3)])


def analysis(panel, cost):
    result = summarize(panel)
    out = dict(grading=distinct_scores(panel), missing_grades=result['missing_grades'],
               missing_initial_drafts=result['missing_empty'], primary=result['compiled_vs_repeat'])
    q = len(panel)
    assert q == cost['valid_plans'] == 24
    assert cost['physical']['calls'] == sum(p['calls'] for p in cost['phases'].values())
    assert cost['physical']['total_tokens'] == sum(p['total_tokens'] for p in cost['phases'].values())
    assert cost['phases']['write']['calls'] + cost['writer_alias_references'] == (
        q - out['missing_initial_drafts'] + sum(v['coverage']['delivered'] for v in result['arms'].values()))
    assert cost['phases']['write']['calls'] >= out['grading']['texts']
    out['arms'] = {}
    for arm in ARMS:
        cell = result['arms'][arm]
        ix = {name:set(v) for name,v in cell['indices'].items()}
        d = cell['drafts']
        assert d['gain'] == d['benefit'] + d['harm'] + d['dispute']
        assert ix['beat_shared'] <= ix['beat_swap']
        assert ix['both'] <= ix['benefit']
        assert ix['full'] <= ix['no_zero'] <= ix['benefit']
        missing = cost['unavailable_writer_slots'].get(arm, 0)
        assert 2*q == cell['coverage']['delivered'] + missing
        events = cell['questions'].copy()
        overlap = len(ix['beat_shared'] & ix['benefit'])
        if arm == 'repeat':
            # The two extra memory-free draws have no intended recipients.
            del events['beat_shared'], events['beat_swap']
            overlap = None
        out['arms'][arm] = dict(questions=events, drafts=d, both_tests=overlap,
                                missing_writers=missing,
                                calls=cost['with_empty'][arm]['calls'],
                                tokens=cost['with_empty'][arm]['total_tokens'])
    return out


def verify(path):
    data = json.loads(path.read_bytes())
    result = analysis(data, json.loads((HERE/'costs.json').read_bytes()))
    result['grades_sha256'] = sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    return result


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('panel', type=Path, nargs='?', default=HERE/'grades.json')
    args = cli.parse_args()
    print(json.dumps(verify(args.panel), sort_keys=True, indent=1, allow_nan=False))
