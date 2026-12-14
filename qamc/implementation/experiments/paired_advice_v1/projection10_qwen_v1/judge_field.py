"""Recover only the Judge field of already graded answers, using the release clarification."""
import argparse
from collections import Counter
import json
from pathlib import Path

import supplement as s

rpe = s.old.frozen.rpe
OTHER = ('FB', 'UPB', 'RII', 'LF', 'VG')


def judge(archive, i, req, reply):
    assert req['messages'][1]['content'].endswith(rpe._decoder()['REPAIR'])
    # A clarification also returns other fields. Never consume them.
    return rpe.parse_figure14(reply, len(archive.rows[i]['persona']))['Judge']


def original(archive, folder, i, j, req):
    if j == 2:
        return archive.lookup(req)
    record = s.load(s.claim_path(folder, req))
    if record['status'] == 'failed':
        assert not record.get('answer') and req['model'] == s.GLM
        record = s.load(s.claim_path(folder / 'recovery', req))
    if record['status'] == 'failed':
        req = s.extended(folder, req)
        path = s.claim_path(folder / 'judge', req)
        if not path.exists():
            return None
        record = s.load(path)
    assert record['key'] == s.digest(req)
    return record.get('answer')


def prepare(private, folder):
    archive = s.old._archive(private)
    rows = list(s.ten.cohort())
    frozen = s.ten.compact(rows)
    assert frozen == s.load(s.HERE.parent / 'projection10.json')
    ordered = sorted(rows, key=lambda r: s.digest(s.ten.compact([r])['profiles'][0]))
    scores = {model: [] for model in s.old.JUDGES}
    jobs, extended = {}, {}
    for k, (i, ref, _) in enumerate(ordered):
        n = len(archive.rows[i]['persona'])
        for model in scores:
            scores[model].append([])
        for j, text in enumerate(s.drafts(i, archive, ref)):
            for model, req in s.old.grading(archive, i, text).items():
                reply = original(archive, folder, i, j, req)
                if not reply:
                    assert (model, k, j) == (s.GLM, 3, 0)
                    extended[model, k, j] = i, s.extended(folder, req)
                    scores[model][k].append(None)
                    continue
                data = rpe.parse_figure14(reply, n)
                assert all(data[f] is not None for f in ('Micro', 'Macro', *OTHER))
                if j == 2:
                    assert [data['Micro'], data['Macro']] == frozen['profiles'][k]['joint_figure14'][model]
                scores[model][k].append([data['Judge'], *[data[f] for f in OTHER]])
                if data['Judge'] is None:
                    jobs[model, k, j] = i, rpe._decoder()['clarify'](req)
    return archive, scores, jobs, extended


def run(private, live, export, extend):
    if not __debug__:
        raise ValueError('Run with assertions enabled')
    root = private.resolve(strict=True)
    folder = root / s.HERE.name
    assert not folder.resolve().is_relative_to(s.HERE.parents[4])
    archive, scores, jobs, extended = prepare(root, folder)
    dest = folder / 'judge'
    previous = s.prior_matches(root, dest, archive, jobs, judge)
    pending = {c: job for c, job in jobs.items()
               if c not in previous and not s.claim_path(dest, job[1]).exists()}
    print('Missing original Judge fields by grader', dict(Counter(c[0] for c in jobs)),
          'reused', len(previous), 'unclaimed', len(pending), flush=True)
    if extend and extended:
        assert not s.prior_matches(root, dest, archive, extended)
        pending.update({c: job for c, job in extended.items() if not s.claim_path(dest, job[1]).exists()})
        print('One separate length recovery for profile 4, original arm only.', flush=True)
    if live and pending:
        s.dispatch(root, dest, pending, 'judge_field')
    filled = []
    for (model, k, j), (i, req) in jobs.items():
        reply = previous.get((model, k, j))
        claim = s.claim_path(dest, req)
        if claim.exists():
            record = s.load(claim)
            assert reply is None and record['key'] == s.digest(req)
            reply = record.get('answer')
        value = judge(archive, i, req, reply)
        if value is not None:
            assert scores[model][k][j][0] is None
            scores[model][k][j][0] = value
            filled.append([model, k + 1, s.ten.ARMS[j]])
    print('Filled Judge fields', len(filled), 'unresolved', len(jobs) - len(filled))
    if export:
        assert len(filled) == len(jobs)
        assert all(all(cell is not None for cell in row) for rows in scores.values() for row in rows)
        doc = dict(arms=list(s.ten.ARMS), fields=['Judge', *OTHER], scores=scores, clarified=filled)
        path = s.HERE / 'severity.json'
        if not path.exists():
            with path.open('x', encoding='utf8') as f:
                json.dump(doc, f, separators=(',', ':'))
                f.write('\n')
        assert s.load(path) == doc


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('private', type=Path)
    p.add_argument('--live', action='store_true')
    p.add_argument('--export', action='store_true')
    p.add_argument('--extend', action='store_true', help='include only the length-truncated GLM control')
    args = p.parse_args()
    run(args.private, args.live, args.export, args.extend)
