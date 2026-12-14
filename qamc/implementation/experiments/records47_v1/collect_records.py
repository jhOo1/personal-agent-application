"""Close only the registered holes. Offline by default, never redraw a request."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
import json
from pathlib import Path
import sys
import time

import replay as r

STAMP = 'records47_v1 b54dc7628fbd'
ROOT = r.HERE
PRIOR = ('linked_prior_v1', 'paired_confirm_v1', 'paired_empty_v1', 'paired_preference_v1',
         'paired_repeat_v1', 'paired_switch_v1', 'paired_third_v1', 'price_coverage_v1',
         'price_switch_v1', 'qamc-tied-grid')


def load(p):
    return json.loads(p.read_bytes())


def private_paths(base):
    base = base.resolve(strict=True)
    assert not base.is_relative_to(ROOT.parents[3])
    return base / ROOT.name, base / 'benchpres-full-qwen'


def check_window(bench, folder):
    assert (bench / 'PAUSE').read_text(encoding='utf-8-sig').strip() == STAMP
    assert load(bench / 'receipts/status.json')['state'] == 'paused'
    for timing in (bench / 'receipts/timings.jsonl', folder / 'timings.jsonl'):
        if timing.exists():
            assert time.time() - timing.stat().st_mtime >= 65


@contextmanager
def owner(folder, bench):
    import msvcrt
    folder.mkdir(exist_ok=True)
    with (folder / 'collect.lock').open('a+b') as f:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            check_window(bench, folder)
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def previous(private, archive, args):
    response = archive.lookup(args)
    if response:
        return response
    for cohort in PRIOR:
        d = private / cohort / 'calls'
        for key in (r.digest(args), r.digest([args, 0]), r.digest([args, 1])):
            path = d / (key + '.json')
            if path.exists():
                rec = load(path)
                assert rec.get('request', args) == args
                if rec.get('answer'):
                    return rec['answer']
                raise RuntimeError('Prior attempt without a usable result')
    return None


def check_request(stage, args):
    assert set(args) == {'temperature', 'messages', 'max_tokens', 'model'}
    assert args['temperature'] == 0
    if stage == 'writer':
        assert args['model'] == r.WRITER and args['max_tokens'] == 8192
    else:
        assert stage == 'grade' and args['model'] in r.JUDGES and args['max_tokens'] == 16384


class Journal:
    def __init__(self, private, archive, live):
        self.private, self.archive = private, archive
        self.folder, self.bench = private_paths(private)
        self.calls = self.folder / 'calls'
        self.client = None
        self.expected = set()
        if live:
            sys.path[:0] = [str(ROOT.parent/'profile_switch_v1'), str(ROOT.parents[1]/'src')]
            from pace import MeasuredClient
            self.calls.mkdir(exist_ok=True)
            self.client = MeasuredClient(self.folder)
            self.client.wait_on_limit = False
            assert len(self.client.request_counts) in (3, 4)
            self.stamp = (self.bench/'receipts/timings.jsonl').stat().st_mtime_ns

    def ask(self, job):
        stage, args = job
        check_request(stage, args)
        key = r.digest(args)
        path = self.calls / (key + '.json')
        prior = previous(self.private, self.archive, args)
        if prior:
            assert not path.exists()
            return prior
        if path.exists():
            rec = load(path)
            assert rec['key'] == key and rec['stage'] == stage
            assert rec['status'] in ('ok', 'failed')
            return rec.get('answer')
        if self.client is None:
            raise RuntimeError('Open request in offline settlement')
        from qamc.ustc import USTCError, final_text
        assert self.stamp == (self.bench/'receipts/timings.jsonl').stat().st_mtime_ns
        assert (self.bench/'PAUSE').read_text('utf-8-sig').strip() == STAMP
        assert not self.client.aborted
        rec = dict(stage=stage, key=key, status='pending')
        with path.open('x', encoding='utf8') as f:
            json.dump(rec, f)
        try:
            data = self.client.complete(**args)
            text = final_text(data)
            rec.update(status='ok' if text else 'failed', answer=text or None, usage=data.get('usage'))
        except (RuntimeError, USTCError) as err:
            rec.update(status='failed', error=type(err).__name__)
            if str(err).startswith(('HTTP 429', 'HTTP 403', 'HTTP 402', 'HTTP 401')):
                self.client.aborted = True
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(rec, ensure_ascii=False), encoding='utf8')
        tmp.replace(path)
        return rec.get('answer')

    def submit(self, stage, jobs):
        keys = {r.digest(v): v for v in jobs.values()}
        assert len(keys) <= {'writer': 8, 'grade': 16}[stage]
        self.expected.update(keys)
        assert len(self.expected) <= 24
        if self.client is not None:
            n = self.client.load_stage(stage, max(1, len(keys)))
        else:
            n = 1
        with ThreadPoolExecutor(n) as pool:
            replies = dict(zip(keys, pool.map(self.ask, [(stage, w) for w in keys.values()])))
        return {k: replies[r.digest(v)] for k, v in jobs.items()}


def complete(private, live=False, offline=False):
    archive, rows, jobs = r.prepare(private)
    assert r.read_manifest() == r.manifest(rows)
    assert r.manifest(rows)['replay'].startswith(STAMP.split()[-1])
    for wire in jobs.values():
        check_request('writer', wire)
        assert not previous(private, archive, wire)
    folder, bench = private_paths(private)
    print('verified', len(rows), 'released rows and', len(jobs), 'open writer inputs', flush=True)
    if not (live or offline):
        return
    with owner(folder, bench) if live else nullcontext():
        journal = Journal(private, archive, live)
        drafts = journal.submit('writer', jobs)
        request = {(i, j): args for i, answer in drafts.items() if answer
                   for j, args in r.grading(archive, i, answer).items()}
        votes = journal.submit('grade', request)
        for i, answer in drafts.items():
            if answer:
                rows[i]['records']['answer'] = r.digest(answer)
                for j in r.JUDGES:
                    rows[i]['records']['grade'][j] = r.parse_grade(archive, i, votes[i, j])
        files = {f.stem for f in journal.calls.glob('*.json')}
        assert files <= journal.expected
        compact = [[i, row['positions'], row['compiled']['request'] == row['records']['request'],
                    [[row[arm]['grade'][judge] for arm in r.ARMS] for judge in r.JUDGES]]
                   for i, row in sorted(rows.items())]
        path = folder/'grades.json'
        if live and not path.exists():
            with path.open('x', encoding='utf8') as f:
                json.dump(compact, f, separators=(',', ':'))
        assert load(path) == compact
        print(len(files), 'reserved. Scores', json.dumps(r.summarize(rows)['scores']))


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('private', type=Path)
    flags = cli.add_mutually_exclusive_group()
    flags.add_argument('--live', action='store_true')
    flags.add_argument('--offline', action='store_true')
    opt = cli.parse_args()
    complete(opt.private, opt.live, opt.offline)
