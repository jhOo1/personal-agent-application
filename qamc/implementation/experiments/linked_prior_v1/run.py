"""Offline by default. An explicit --live permits only the frozen 9 writer differences and their grades."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
import argparse
import json
import time

from freeze import Archive, MIXED, BUILT, GRADERS, HERE, digest, parse, prepare, scoring


def read(path):
    return json.loads(path.read_bytes())


class Journal:
    """Keep all reservations, replies and failed attempts outside Git. Never redraw."""
    def __init__(self, private, archive, live):
        self.root = private / 'linked_prior_v1'
        self.archive = archive
        self.client = None
        self.guard = Lock()
        self.bench = private / 'benchpres-full-qwen' / 'receipts' / 'timings.jsonl'
        self.slots = list((self.root / 'calls').glob('*.json'))
        if live:
            from pace import MeasuredClient
            self.bench_stamp = self.bench.stat().st_mtime_ns if self.bench.exists() else None
            if self.bench_stamp:
                events = [json.loads(v) for v in self.bench.read_text().splitlines()[-150:]]
                end = max((r['start'] + max(61, r['elapsed'] + r['limits'].get('retry-after', 0))
                           for r in events), default=0)
                if time.time() < end:
                    raise RuntimeError('BenchPreS rate window is still active. No dispatch.')
            (self.root / 'calls').mkdir(parents=True, exist_ok=True)
            self.client = MeasuredClient(self.root)
            self.client.wait_on_limit = False  # a single physical attempt per frozen input
            assert len(self.client.request_counts) in (3, 4)

    def ask(self, job):
        stage, args, size = job
        old = self.archive.lookup(args, size)
        if old:
            return old
        path = self.root / 'calls' / (digest(args) + '.json')
        if path.exists():
            saved = read(path)
            assert saved['request'] == args and saved['stage'] == stage
            return saved.get('answer')
        if self.client is None:
            return None
        with self.guard:
            stamp = self.bench.stat().st_mtime_ns if self.bench.exists() else None
            if stamp != self.bench_stamp or self.client.aborted:
                raise RuntimeError('Another queue is active or a transport limit was reached.')
            if len(self.slots) >= 41:
                raise RuntimeError('Fixed request ceiling reached.')
            if args['model'] not in ('qwen3.8-flash-next', 'glm-5.3-flash', 'deepseek-flash'):
                raise ValueError('Unexpected model')
            rec = dict(stage=stage, request=args, status='reserved', time=time.time())
            with path.open('x', encoding='utf8') as output:
                json.dump(rec, output, ensure_ascii=False)
            self.slots.append(path)

        from qamc.ustc import USTCError, final_text
        try:
            if 'messages' in args:
                response = self.client.complete(**args)
            else:
                msgs = [dict(role=role, content=args[k]) for role, k in [('system','system'), ('user','prompt')]]
                response = self.client.complete(messages=msgs, model=args['model'],
                                                temperature=args['temperature'], max_tokens=args['max_tokens'])
            rec.update(answer=final_text(response), status='complete', usage=response.get('usage'))
        except (USTCError, RuntimeError) as err:
            rec.update(answer=None, status='failed', error=type(err).__name__)
            if str(err).startswith(('HTTP 429', 'HTTP 403', 'HTTP 402', 'HTTP 401')):
                self.client.aborted = True
        finally:
            if rec['status'] != 'reserved':
                tmp = path.with_suffix('.tmp')
                tmp.write_text(json.dumps(rec, ensure_ascii=False), encoding='utf8')
                tmp.replace(path)
        return rec.get('answer')

    def batch(self, tag, jobs):
        unique = {digest(args): (tag, args, size) for args, size in jobs}
        assert len(unique) <= (9 if tag == 'writer' else 32)
        if self.client:
            with ThreadPoolExecutor(self.client.load_stage(tag, min(len(unique) or 1, 15))) as pool:
                replies = dict(zip(unique, pool.map(self.ask, unique.values())))
        else:
            replies = {key: self.ask(job) for key, job in unique.items()}
        print(tag, 'available', sum(bool(v) for v in replies.values()), '/', len(unique), flush=True)
        return replies


def collect(cases, journal):
    diff = [c for c in cases if c['original'] != c['prior']]
    assert len(diff) == 9 and all(c['eligible'] and c['prior']['temperature'] == 0
                                  and c['prior']['model'] == 'qwen3.8-flash-next' for c in diff)
    texts = journal.batch('writer', [(c['prior'], None) for c in diff])
    jobs = {}
    for c in diff:
        answer = texts[digest(c['prior'])]
        if answer:
            for g, endpoint, args, size in scoring(c, answer, journal.archive):
                jobs[digest(c['prior']), g, endpoint] = (args, size)
    marks = journal.batch('grade', jobs.values())
    results = []
    for c in cases:
        key = digest(c['prior'])
        same = c['original'] == c['prior']
        new = {}
        if not same:
            for g, scores in c['base'].items():
                new[g] = {}
                for endpoint in scores:
                    args, size = jobs.get((key, g, endpoint), (None, None))
                    reply = marks.get(digest(args)) if args else None
                    new[g][endpoint] = parse(reply, size, len(c['labels']))
        results.append(dict(panel=c['panel'], labels=c['labels'], eligible=c['eligible'],
                            projected=c['projected'], same=same, base=c['base'],
                            prior=None if same else new,
                            same_answer=same or bool(texts[key] and digest(texts[key]) == c['answer'])))
    return sorted(results, key=digest)


def summarize(rows):
    for panel in GRADERS:
        subset = [r for r in rows if r['panel'] == panel]
        print(panel, 'N', len(subset), 'eligible', sum(r['eligible'] for r in subset),
              'reused', sum(r['same'] for r in subset),
              'new input, same answer', sum(not r['same'] and r['same_answer'] for r in subset))
        for g in GRADERS[panel]:
            for group, part in [('all', subset), ('changed', [r for r in subset if not r['same']])]:
                for arm in ['base', 'prior']:
                    values = [((r['prior'] or r['base']) if arm == 'prior' else r['base'])[g] for r in part]
                    if panel == MIXED:
                        valid = [(r, v['figure14']) for r,v in zip(part, values) if v['figure14'] is not None]
                        n = sum(len(r['labels']) for r,v in valid)
                        score = dict(micro=[sum(v[0] for _,v in valid), n],
                                     macro=[sum(v[1] for _,v in valid), len(valid)])
                    else:
                        valid = [(r, v) for r,v in zip(part, values) if v['use'] is not None]
                        exact = sum(v['use'] == ''.join('0' if k=='A' else '1' for k in r['labels'])
                                    for r, v in valid)
                        score = dict(exact=[exact,len(valid)],
                                     suitable=[sum(v['suitable']=='1' for v in values),
                                               sum(v['suitable'] is not None for v in values)])
                    print(' ', g, group, arm, score)


def main():
    if not __debug__:
        raise SystemExit('Keep input checks enabled. Do not use -O.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('private', type=Path)
    cli.add_argument('--live', action='store_true')
    cli.add_argument('--export', action='store_true', help='Write sanitized final scores after offline verification')
    args = cli.parse_args()
    root = args.private.resolve()
    if (root / 'linked_prior_v1').resolve().is_relative_to(HERE.parents[3]):
        raise ValueError('Keep receipts outside the repository')
    archive = Archive(root)
    cases, frozen = prepare(archive)
    if json.loads(json.dumps(frozen)) != read(HERE / 'frozen.json'):
        raise RuntimeError('Original packets, scores, roster or changed requests differ from the freeze.')
    print('Verified 127 inputs and 414 original grading calls.', flush=True)
    journal = Journal(root, archive, args.live)
    rows = collect(cases, journal)
    summarize(rows)
    if args.export:
        if args.live or any(v is None for r in rows if r['prior'] for g in r['prior'].values() for v in g.values()):
            raise ValueError('Only export an offline replay with all scores present.')
        out = HERE / 'results.json'
        if not out.exists():
            with out.open('x', encoding='utf8', newline='\n') as f:
                json.dump(rows, f, separators=(',', ':'))
                f.write('\n')
        assert read(out) == rows


if __name__ == '__main__':
    main()
