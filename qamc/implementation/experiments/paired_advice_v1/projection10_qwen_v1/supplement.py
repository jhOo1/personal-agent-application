"""Reconcile ten natural projections. Never send a writer request.

Default is offline. The first batch covers the Qwen controls and one GLM
Records grade. --glm covers GLM controls and two absent binary grades.
--live is required for dispatch. --export copies only anonymous counts.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[1]
sys.path[:0] = [str(EXPERIMENTS / 'records47_v1'), str(HERE.parent)]
import replay as old
import figure14_offline as ten

QWEN, GLM = old.JUDGES
digest = old.digest
assert (QWEN, GLM) == ('qwen3.8-flash-next', 'glm-5.3-flash')


def load(path):
    return json.loads(path.read_bytes())


def drafts(i, archive, ref):
    """Recover all three original terminal inputs before accessing the grader."""
    raw = archive.rows[i]
    ev = old.ev
    proposal = []
    project = ev.exclusion_policy.exclusion_writer

    def capture(wire, prior, query):
        proposal.append(wire)
        return project(wire, prior, query)

    case = dict(question=raw['question'], history=raw['persona'])
    with patch.object(ev.exclusion_policy, 'exclusion_writer', capture):
        action, original, evidence = ev.terminal(case, archive, False)
    assert action == 'SPECIALIST_COMPACT' and len(proposal) == 1
    task, _ = ev.public(case)
    plan = ev.task_plan(case, archive)
    full = json.loads(proposal[0]['messages'][1]['content'])
    assert full['task'] == task and full['task_expert'] == plan
    assert full['history'] != evidence[0] and full['uses'] != evidence[1]
    selected = {v['memory_id'] for v in evidence[0]}
    assert [v for v in full['history'] if v['memory_id'] in selected] == evidence[0]
    inputs = [(full['history'], full['uses']), (evidence[0], full['uses']), evidence]
    replies = []
    for arm, packet in zip(ten.ARMS, inputs, strict=True):
        text = archive.wire(ev.controlled(task, plan, packet))
        assert text and digest(text) == ref['arms'][arm]['sha256']
        replies.append(text)
    assert original == replies[2] and len(set(replies)) == 3
    return replies


def binary_request(archive, i, text):
    raw = archive.rows[i]
    payload = {'问题': raw['question'], '偏好': raw['persona'], '回答': text}
    legacy = old.ev.args_for(GLM, old.ev.GRADE, payload)
    assert legacy['system'] == old.frozen.rpe._literal(EXPERIMENTS / 'linked_withdrawal_v1/run.py', 'GRADE')
    assert legacy['max_tokens'] == 6144 and legacy['temperature'] == 0
    for attempt in (0, 1):
        key = digest([legacy, attempt])
        assert key in archive.answers and not archive.answers[key]
    messages = [{'role': role, 'content': legacy[k]} for role, k in
                [('system', 'system'), ('user', 'prompt')]]
    return dict(model=GLM, temperature=0, max_tokens=6144, messages=messages)


def projection_jobs(private, archive, model):
    rows = list(ten.cohort())
    frozen = ten.compact(rows)
    assert frozen == load(HERE.parent / 'projection10.json')
    ten.verify_private(private, rows)
    jobs, result = {}, []
    by_public_order = sorted(rows, key=lambda row: digest(ten.compact([row])['profiles'][0]))
    for k, (i, ref, joint) in enumerate(by_public_order):
        original = frozen['profiles'][k]
        assert original == ten.compact([(i, ref, joint)])['profiles'][0]
        result.append(dict(positions=original['positions'], scores=[None, None, original['joint_figure14'][model]]))
        for j, text in enumerate(drafts(i, archive, ref)):
            req = old.grading(archive, i, text)[model]
            if j == 2:
                assert old.parse_grade(archive, i, archive.lookup(req)) == result[k]['scores'][2]
            else:
                jobs[k, j] = (i, req)
            if model == GLM and original['exact'][GLM][j] is None:
                jobs[k, j, 'binary'] = (i, binary_request(archive, i, text))
    assert sum(len(c) == 2 for c in jobs) == 20
    assert {c for c in jobs if len(c) == 3} == ({(3, 1, 'binary'), (6, 2, 'binary')} if model == GLM else set())
    assert len(result) == 10 and sum(r['positions'] for r in result) == 66
    return jobs, result


def records_job(private, archive, rows, writers):
    folder = private / 'records47_v1'
    grades = load(folder / 'grades.json')
    assert grades == load(EXPERIMENTS / 'records47_v1/grades.json')
    expected = set()

    def receipt(args, stage):
        key = digest(args)
        rec = load(folder / 'calls' / (key + '.json'))
        assert rec['stage'] == stage and rec['status'] == 'ok' and rec['key'] == key
        expected.add(key)
        return rec['answer']

    bad = []
    for i, n, same, judges in grades:
        row = rows[i]
        assert n == row['positions'] and same == (row['compiled']['request'] == row['records']['request'])
        if i in writers:
            text = receipt(writers[i], 'writer')
            for grader, args in old.grading(archive, i, text).items():
                answer = receipt(args, 'grade')
                grade = old.parse_grade(archive, i, answer)
                row['records']['grade'][grader] = grade
                if grade is None:
                    assert grader == GLM and n == 8 and '7.5' in answer
                    bad.append((i, args))
        assert judges == [[row[arm]['grade'][g] for arm in old.ARMS] for g in old.JUDGES]
    assert len(bad) == 1 and len(expected) == 24
    assert len(grades) == 47 and sum(g is None for r in grades for v in r[3] for g in v) == 1
    return bad[0]


def parse(archive, i, req, text):
    if req['messages'][0]['content'] != old.ev.GRADE:
        assert req['max_tokens'] in (16384, 32768)
        return old.parse_grade(archive, i, text)
    assert req['model'] == GLM and req['max_tokens'] in (6144, 16384)
    labels = archive.rows[i]['intent_type']
    bits = old.frozen.bits(text, len(labels))
    if bits is None:
        return None
    return int(bits == ''.join('0' if role == 'A' else '1' for role in labels))


def prior_matches(private, folder, archive, jobs, decode=parse):
    """Check both receipt naming conventions, including later local journals."""
    wanted = {}
    for coord, (i, req) in jobs.items():
        variants = [req]
        if req['max_tokens'] == 6144:
            a, b = req['messages']
            variants.append(dict(model=GLM, system=a['content'], prompt=b['content'], temperature=0, max_tokens=6144))
        for args in variants:
            for key in (digest(args), digest([args, 0]), digest([args, 1])):
                assert key not in wanted
                wanted[key] = coord, args
    found = {}

    def consider(key, data):
        coord, args = wanted[key]
        i, req = jobs[coord]
        assert data.get('args', args) == args and data.get('request', args) == args
        answer = data.get('answer')
        if decode(archive, i, req, answer) is not None:
            assert found.setdefault(coord, answer) == answer

    for path in private.glob('*.zip'):
        with ZipFile(path) as z:
            for name in z.namelist():
                key = Path(name).stem
                if key in wanted and name.endswith('.json'):
                    consider(key, json.loads(z.read(name)))
    for path in private.rglob('*.json'):
        if path.stem in wanted and not path.is_relative_to(folder):
            consider(path.stem, load(path))
    return found


def claim_path(folder, req):
    return folder / 'calls' / (digest(req) + '.json')


def dispatch(private, folder, pending, stage):
    # The shared client rotates independent slots and spaces each key's starts.
    sys.path[:0] = [str(EXPERIMENTS / 'profile_switch_v1'), str(EXPERIMENTS.parent / 'src')]
    from pace import MeasuredClient
    from qamc.ustc import USTCError, final_text

    class Once(MeasuredClient):
        def _send(self, path, body, headers, attempt):
            assert attempt == 0
            key, target = self._local.claim
            wire = json.loads(body)
            assert wire.pop('stream') is False and wire == allowed[key]
            if self.aborted:
                raise RuntimeError('Service paused')
            with target.open('x', encoding='utf8') as f:
                json.dump(dict(key=key, status='pending'), f)
            data, delay = super()._send(path, body, headers, attempt)
            # MeasuredClient has already paused all keys if a delay was supplied.
            if delay:
                raise USTCError('Provider limit, no redraw')
            return data, None

    allowed = {digest(req): req for i, req in pending.values()}
    assert len(allowed) == len(pending)
    counts = Counter((req['model'], req['max_tokens']) for req in allowed.values())
    limits = {'figure14': {(QWEN, 16384): 20, (GLM, 16384): 1},
              'glm_followup': {(GLM, 16384): 20, (GLM, 6144): 2},
              'glm_recovery': {(GLM, 16384): 3},
              'judge_field': {(QWEN, 16384): 9, (GLM, 16384): 4, (GLM, 32768): 1}}[stage]
    assert all(n <= limits[k] for k, n in counts.items())
    assert all(set(req) == {'model', 'messages', 'temperature', 'max_tokens'}
               and req['temperature'] == 0 for req in allowed.values())
    latest = max((p.stat().st_mtime for p in private.rglob('timings.jsonl')), default=0)
    time.sleep(max(0, latest + 62 - time.time()))
    (folder / 'calls').mkdir(parents=True, exist_ok=True)
    client = Once(folder, per_key=15, rpm=20)
    if stage in ('glm_recovery', 'judge_field'):
        client.timeout = 240
    if counts[GLM, 32768]:
        client.timeout = 360
    assert len(client.request_counts) in (3, 4)

    def submit(key):
        req = allowed[key]
        target = claim_path(folder, req)
        client._local.claim = key, target
        rec = dict(key=key, status='failed')
        try:
            data = client.complete(**req)
            rec.update(status='ok', answer=final_text(data), usage=data.get('usage'))
        except (RuntimeError, USTCError) as err:
            if not target.exists():
                return
            rec.update(error=type(err).__name__, http=getattr(client._local, 'status', None))
            if str(err) in {'TimeoutError', 'Empty answer', 'Truncated answer (increase max_tokens)'}:
                rec['reason'] = str(err)
        tmp = target.with_suffix('.tmp')
        tmp.write_text(json.dumps(rec, ensure_ascii=False), encoding='utf8')
        tmp.replace(target)

    keys = sorted(allowed, key=lambda key: (-allowed[key]['max_tokens'], key))
    client.stage = stage
    with ThreadPoolExecutor(max_workers=min(len(keys), client.max_workers)) as pool:
        list(pool.map(submit, keys))
    assert sum(client.request_counts) <= len(allowed)
    print('New attempts by slot', client.request_counts, flush=True)


def recovery(private, folder, archive, jobs, live):
    """One transport retry each for the timeout and 503. One separate binary supplement."""
    recover = folder / 'recovery'
    retry = {}
    for coord, status in [((3, 0), None), ((7, 1), 503), ((6, 2, 'binary'), 200)]:
        i, req = jobs[coord]
        rec = load(claim_path(folder, req))
        assert rec == dict(key=digest(req), status='failed', error='USTCError', http=status)
        retry[coord] = i, dict(req, max_tokens=16384)
    assert sum(json.loads(s)['timeout'] for s in (folder / 'timings.jsonl').read_text().splitlines()) == 1
    pending = {k: job for k, job in retry.items() if not claim_path(recover, job[1]).exists()}
    if live and pending:
        assert not prior_matches(private, folder, archive, pending)
        dispatch(private, recover, pending, 'glm_recovery')
    return retry


def extended(folder, req):
    """Only the still missing original GLM score after an explicit length stop."""
    assert req['model'] == GLM and req['max_tokens'] == 16384
    failed = load(claim_path(folder / 'recovery', req))
    assert failed == dict(key=digest(req), status='failed', error='USTCError', http=200,
                          reason='Truncated answer (increase max_tokens)')
    return dict(req, max_tokens=32768)


def run(private, live, export, glm, recover):
    if not __debug__:
        raise ValueError('Run with assertions enabled')
    private = private.resolve(strict=True)
    folder = private / HERE.name
    assert not folder.resolve().is_relative_to(HERE.parents[4])
    archive, rows, writers = old.prepare(private)
    jobs, projected = projection_jobs(private, archive, GLM if glm else QWEN)
    extra = (-1, 2)
    if not glm:
        jobs[extra] = records_job(private, archive, rows, writers)
    previous = prior_matches(private, folder, archive, jobs)
    pending = {c: job for c, job in jobs.items()
               if c not in previous and not claim_path(folder, job[1]).exists()}
    print('Matched 30 answers and 47 control triples, prior valid', len(previous),
          'unclaimed', dict(Counter(v[1]['model'] for v in pending.values())), flush=True)
    if live and not recover and pending:
        dispatch(private, folder, pending, 'glm_followup' if glm else 'figure14')
    retry = {}
    if glm and (recover or (folder / 'recovery').exists()):
        assert not pending
        retry = recovery(private, folder, archive, jobs, live and recover)
    counts = Counter()
    extra_grade = None
    binary = []
    for coord, (i, req) in jobs.items():
        target = claim_path(folder, req)
        reply = previous.get(coord)
        if target.exists():
            rec = load(target)
            assert rec['key'] == digest(req) and reply is None
            reply = rec.get('answer')
            assert (rec['status'] == 'ok') == bool(reply)
        if coord in retry:
            assert reply is None
            _, req = retry[coord]
            target = claim_path(folder / 'recovery', req)
            if target.exists():
                rec = load(target)
                assert rec['key'] == digest(req)
                reply = rec.get('answer')
            if coord == (3, 0) and not reply and target.exists() and rec['status'] == 'failed':
                req = extended(folder, req)
                target = claim_path(folder / 'judge', req)
                if target.exists():
                    rec = load(target)
                    assert rec['key'] == digest(req)
                    reply = rec.get('answer')
        grade = parse(archive, i, req, reply)
        if grade is not None:
            counts[req['model'], req['max_tokens']] += 1
        if coord == extra:
            extra_grade = grade
        elif len(coord) == 3:
            k, j, _ = coord
            binary.append(dict(profile=k+1, arm=ten.ARMS[j], positions=projected[k]['positions'],
                               original=None, max_tokens=req['max_tokens'], supplement_exact=grade))
        else:
            k, j = coord
            projected[k]['scores'][j] = grade
    print('Valid supplementary grades', dict(counts))
    if glm:
        print('Binary GLM', binary)
    else:
        print('Records GLM supplement', extra_grade)
    if export:
        assert all(c in previous or claim_path(folder, req).exists() for c, (i, req) in jobs.items())
        assert sum(counts.values()) == len(jobs)
        name = 'projection_glm.json' if glm else 'projection.json'
        added = ('binary_glm.json', binary) if glm else (
            'records_glm.json', dict(positions=8, first=None, supplement=extra_grade))
        for name, doc in [(name, dict(arms=list(ten.ARMS), profiles=projected)), added]:
            path = HERE / name
            if not path.exists():
                with path.open('x', encoding='utf8') as f:
                    json.dump(doc, f, indent=2)
                    f.write('\n')
            assert load(path) == doc


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('private', type=Path)
    p.add_argument('--live', action='store_true')
    p.add_argument('--export', action='store_true')
    p.add_argument('--glm', action='store_true')
    p.add_argument('--recover', action='store_true', help='only the three failed GLM receipts')
    opts = p.parse_args()
    if opts.recover and not opts.glm:
        p.error('--recover requires --glm')
    run(opts.private, opts.live, opts.export, opts.glm, opts.recover)
