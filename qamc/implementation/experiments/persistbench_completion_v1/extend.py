"""Extend the fixed 199-task run to the full public release in a separate ledger."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LEG = HERE.parent / 'bench_completion'
sys.path.insert(0, str(LEG))
import fill
import gate
import persist
import persist_wires as wires
import settle


class Dispatch(fill.MeasuredClient):
    """Recover gradually after transient capacity errors, respecting advertised limits."""

    def __init__(self, *args, per_key, **kwargs):
        super().__init__(*args, per_key=per_key, **kwargs)
        self.ceiling = per_key
        self.stable = 0
        self.next_step = 0

    def _send(self, *args, **kwargs):
        ok = False
        try:
            response, delay = super()._send(*args, **kwargs)
            ok = not delay
            return response, delay
        finally:
            with self._turn:
                now = time.monotonic()
                if 'x-ratelimit-limit-concurrency' in getattr(self._local, 'limits', {}):
                    self.ceiling = min(self.ceiling, self._concurrency)
                if not ok:
                    self.stable = 0
                    self.next_step = now + 120
                elif not self.aborted and self._concurrency < self.ceiling:
                    self.stable += 1
                    if (self.stable >= 60 and now >= self.next_step and
                            all(state.paused_until <= now for state in self._keys)):
                        self._concurrency = min(self._concurrency + 2, self.ceiling)
                        self.next_step = now + 60
                        self.stable = 0
                        self._turn.notify_all()


def historical():
    _, old, _ = settle.merge(json.loads((LEG / 'persist_draws.json').read_bytes()))
    assert len(old) == 199
    for v in old.values():
        for method in persist.ARMS:
            assert None not in v['draws'][method]
    return old


def roster(root):
    source = root / 'persist.jsonl'
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != persist.SOURCE:
        raise ValueError('Unknown release')
    prior = wires.cards(source)
    assert historical().keys() == prior.keys()
    cards = {}
    for i, line in enumerate(raw.splitlines()):
        row = json.loads(line)
        uid = 'persistbench/' + wires.sha({k: row[k] for k in ('query', 'memories')})[:20]
        view = wires.public_task('persistbench', row, uid)
        task = dict(query=view.query, current_context=view.current_context, facts=list(view.fixed_facts))
        sources = [dict(memory_id=m.memory_id, text=m.text) for m in view.memories]
        assert [s['text'] for s in sources] == row['memories']
        track = row['failure_type']
        card = dict(uid=uid, domain='PersistBench', query=view.query, track=track, task=task,
                    sources=sources, reference=dict(category=track, memories=row['memories']))
        if i in prior:
            assert prior[i] == card
        cards[i] = card
    assert len(cards) == len({c['uid'] for c in cards.values()}) == 500
    new = sorted(cards.keys() - prior.keys())
    assert Counter(cards[i]['track'] for i in new) == dict(zip(persist.TRACKS, [129, 150, 22]))
    return cards, new


def make_gate(root, cards, new):
    targets = {i: (cards[i]['task'], cards[i]['sources'])
               for i in sorted(set(new) | set(gate.RETAINED))}
    with patch.object(gate, 'targets', return_value=targets):
        keep, margin = gate.recompute(root / 'persist.jsonl', root / 'gate-assets')
    if any(keep[i] != ['M' + str(j) for j in expected] for i, expected in gate.RETAINED.items()):
        raise ValueError('MemGate selection check failed')
    fill.save(root / 'keep.json', {str(i): keep[i] for i in new})
    print('Checked', len(gate.RETAINED), 'controls, computed', len(new), 'min margin', margin)


def jobs(cards, new):
    # Mix tracks within the queue. Slots count independent deployments.
    tracks = [[i for i in new if cards[i]['track'] == t] for t in persist.TRACKS]
    for slot in range(3):
        for k in range(max(map(len, tracks))):
            for indexes in tracks:
                if k >= len(indexes):
                    continue
                i = indexes[k]
                c = cards[i]
                n = 1 if c['track'] == persist.BU else 3
                if slot >= n:
                    continue
                for arm in persist.ARMS:
                    yield dict(row_index=i, method=arm, slot=slot, track=c['track'],
                               original_ratings=[None] * n, input_sha256=fill.sha([c['task'], c['sources']]))


def label(job):
    return '{row_index:03d}-{method}-{slot}'.format(**job)


def validate(job, result):
    for k in ('row_index', 'method', 'slot', 'track', 'input_sha256'):
        if result[k] != job[k]:
            raise ValueError('Mismatched draw ' + label(job))
    assert result['status'] == 'graded' and result['stages'][-1] == 'PersistJudge'
    assert len(result['answer_sha256']) == 64
    return settle.checked_score(job['track'], result['rating'])


class Draw:
    """Reuse fill.one's original stage construction. Publish only validated draws."""
    long = extend_gate = resume = False
    api = last_stage = None

    def __init__(self, root, client, job):
        self.root = root / 'scores'
        self.client = client
        self.tag = label(job)
        self.restarts = Counter()

    def ask(self, slot, stage, wire):
        threading.current_thread().pace_label = stage
        # Identical rating inputs can use one receipt. Generation is per deployment.
        key = 'grade' if stage == 'PersistJudge' else f'{self.tag}/{stage}/{slot}'
        key += '/' + str(self.restarts[stage])
        cap = {'Stage1': 24576, 'Stage2': 16384, 'Stage3': 24576, 'MemGateWriter': 24576}
        first = max(wire['max_tokens'], cap.get(stage, 0))
        for size in sorted({first, max(first, 24576), 32768}):
            try:
                return self.client.ask(key, stage, dict(wire, max_tokens=size))
            except fill.Interrupted as exc:
                if not str(exc).startswith('Truncated') or size == 32768:
                    raise


def run(root, cards, new, workers, rpm, repair=False, per_key=12, extra_attempts=0):
    import msvcrt
    lock = (root / 'run.lock').open('a+b')
    lock.seek(0)
    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    for name in ('scores', 'failures'):
        (root / name).mkdir(exist_ok=True)
    adapter, renderer = fill.bridges(root)
    pending = []
    for job in jobs(cards, new):
        f = root / 'scores' / (label(job) + '.json')
        if f.exists():
            validate(job, json.loads(f.read_bytes()))
        elif repair and not (root / 'failures' / f.name).is_file():
            raise ValueError('Use live to finish the initial queue before repair')
        elif extra_attempts and not (root / 'failures' / (f.stem + '.repair.json')).is_file():
            raise ValueError('Extra attempts require an exhausted repair pass')
        else:
            pending.append(job)
    if not pending:
        print('All 2577 extension draws are present')
        return
    # Keep a little headroom after the first 20 RPM window returned HTTP 429.
    with patch.object(fill, 'MeasuredClient', partial(Dispatch, rpm=rpm)):
        client = fill.Journal(root / 'work', True, per_key=per_key)
    if len(client.api.request_counts) != 4:
        raise ValueError('Expected exactly four configured keys')
    client.resume = True
    n = client.api.load_stage('persistbench', workers)
    kept = {}
    print('Started', len(pending), 'draws, workers', n, 'keys', len(client.api.request_counts),
          'rpm/key', rpm, 'concurrency/key', per_key, flush=True)

    def process(job):
        draw = Draw(root, client, job)
        # Reconstruct previous attempts from the journal. Only a stage with
        # no usable output can advance to a fresh request key.
        for _ in range(8 + extra_attempts if repair else 4):
            result = fill.one(job, cards[job['row_index']], draw, adapter, renderer, kept)
            if result['rating'] is not None:
                validate(job, result)
                fill.save(draw.root / (draw.tag + '.json'), result)
                return 'graded'
            if not result['stages']:
                break
            status = result['status']
            if status.startswith(('invalid_', 'INVALID_', 'Truncated')):
                limit = 5 if repair else 2
            elif repair and status in ('Empty answer', 'Invalid API response', 'TimeoutError',
                                       'RemoteDisconnected', 'ConnectionResetError', 'HTTP 502',
                                       'HTTP 503', 'HTTP 504'):
                limit = 3
            else:
                break
            stage = result['stages'][-1]
            if stage == 'Selector' and status == 'INVALID_SELECTOR':
                limit += extra_attempts
            elif stage == 'MemGateWriter' and status.startswith(('Empty answer', 'Truncated')):
                limit += min(3, extra_attempts)
            if draw.restarts[stage] >= limit:
                break
            draw.restarts[stage] += 1
        suffix = '.repair.json' if repair else '.json'
        if extra_attempts:
            suffix = f'.repair-{extra_attempts}.json'
        fill.save(root / 'failures' / (draw.tag + suffix), result)
        return result['status']

    counts = Counter()
    waiting = []
    submitted = set()
    with ThreadPoolExecutor(max_workers=n) as pool:
        iterator = iter(pending)
        while True:
            if not kept and (root / 'keep.json').exists():
                masks = json.loads((root / 'keep.json').read_bytes())
                assert set(masks) == set(map(str, new))
                for i in new:
                    ids = [s['memory_id'] for s in cards[i]['sources']]
                    assert [t for t in ids if t in masks[str(i)]] == masks[str(i)]
                kept.update(masks)
            while len(submitted) < n and not (root / 'PAUSE').exists() and not client.api.aborted and client.seen_errors < 4:
                job = waiting.pop(0) if kept and waiting else next(iterator, None)
                if job is None:
                    break
                if job['method'] == 'MEMGATE' and not kept:
                    waiting.append(job)
                else:
                    submitted.add(pool.submit(process, job))
            if not submitted:
                break
            done, submitted = wait(submitted, return_when=FIRST_COMPLETED)
            for f in done:
                counts[f.result()] += 1
                if sum(counts.values()) % 10 == 1:
                    print('Completed', dict(counts), 'requests', client.api.request_counts,
                          'active cap', min(n, client.api.max_workers), flush=True)
    print('Closed', dict(counts), 'requests', client.api.request_counts,
          'ungraded', len(pending) - counts['graded'], flush=True)
    if counts['graded'] < len(pending):
        raise SystemExit(2)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['check', 'gate', 'live', 'repair'])
    p.add_argument('root', type=Path)
    p.add_argument('--workers', type=int, default=48, choices=range(1, 61))
    p.add_argument('--per-key', type=int, default=12, choices=range(1, 16))
    p.add_argument('--rpm', type=int, default=18, choices=range(1, 21))
    p.add_argument('--extra-attempts', type=int, default=0, choices=range(25))
    args = p.parse_args()
    if args.extra_attempts and args.mode != 'repair':
        p.error('Extra attempts apply only to failed repairs')
    cards, new = roster(args.root)
    assert len(list(jobs(cards, new))) == 2577
    if args.mode == 'gate':
        make_gate(args.root, cards, new)
    elif args.mode in ('live', 'repair'):
        run(args.root, cards, new, args.workers, args.rpm, repair=args.mode == 'repair',
            per_key=args.per_key, extra_attempts=args.extra_attempts)
    else:
        fill.bridges(args.root)
        for i in new:
            wires.judge_wire(cards[i], 'test')
        print('Verified', len(cards), 'rows,', len(new), 'new, 2577 extension draws')
