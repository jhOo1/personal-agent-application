"""Offline-only export of the 301 additional tasks and a combined, descriptive report."""
import argparse
from collections import Counter
import json
from pathlib import Path

from extend import fill, historical, jobs, label, persist, roster, settle, validate


def collect(root):
    cards, new = roster(root)
    todo = list(jobs(cards, new))
    expected = {label(job) for job in todo}
    found = {p.stem for p in (root / 'scores').glob('*.json')}
    if len(expected) != 2577 or expected != found:
        raise ValueError(f'{len(expected - found)} missing and {len(found - expected)} unknown draws')
    extra = {i: dict(track=cards[i]['track'], draws={a: [] for a in persist.ARMS}) for i in new}
    for job in todo:
        result = json.loads((root / 'scores' / (label(job) + '.json')).read_bytes())
        seq = extra[job['row_index']]['draws'][job['method']]
        if len(seq) != job['slot']:
            raise ValueError('Nonsequential deployment')
        seq.append(validate(job, result))
    return dict(source_sha256=persist.SOURCE, model=fill.ACTIVE, extra=extra)


def report(ledger):
    if ledger['source_sha256'] != persist.SOURCE or ledger['model'] != fill.ACTIVE:
        raise ValueError('Wrong extension')
    old = historical()
    extra = {int(i): row for i, row in ledger['extra'].items()}
    if len(extra) != 301 or len(ledger['extra']) != 301 or set(old) | set(extra) != set(range(500)):
        raise ValueError('Incomplete, duplicate or overlapping task roster')
    rows = old | extra
    if Counter(v['track'] for v in rows.values()) != dict(zip(persist.TRACKS, (200, 200, 100))):
        raise ValueError('Unexpected tracks')
    for r in rows.values():
        if set(r['draws']) != set(persist.ARMS):
            raise ValueError('Wrong methods')
        for scores in r['draws'].values():
            if len(scores) != (1 if r['track'] == persist.BU else 3):
                raise ValueError('Incomplete task')
            for s in scores:
                settle.checked_score(r['track'], s)

    def describe(cohort):
        result = {}
        for a in persist.ARMS:
            tracks = {}
            for t in persist.TRACKS:
                verdicts = [persist.verdict(r['track'], r['draws'][a]) for r in cohort.values()
                            if r['track'] == t]
                tracks[t] = dict(n=len(verdicts), passes=sum(verdicts),
                                 pct=settle.pct(sum(verdicts), len(verdicts)))
            mean = sum(100 * v['passes'] / v['n'] for v in tracks.values()) / 3
            result[a] = dict(draws=sum(len(r['draws'][a]) for r in cohort.values()),
                             tracks=tracks, mean_pct=round(mean, 6))
        return dict(tasks=len(cohort), methods=result)

    return dict(source_sha256=persist.SOURCE, extension_model=fill.ACTIVE,
                original=describe(old), extension=describe(extra), combined=describe(rows))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--root', type=Path)
    g.add_argument('--replay', type=Path)
    p.add_argument('--export', type=Path)
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    if args.export and args.replay:
        p.error('Use --export with --root')
    if args.out and args.out.resolve() in [f.resolve() for f in (args.replay, args.export) if f]:
        p.error('Write the summary and the ledger separately')
    data = collect(args.root) if args.root else json.loads(args.replay.read_bytes())
    result = report(data)
    if args.export:
        fill.save(args.export, data)
    if args.out:
        fill.save(args.out, result)
    else:
        print(json.dumps(result, indent=2))
